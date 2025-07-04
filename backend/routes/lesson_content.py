import os
import uuid
import tempfile
import logging
from typing import List, Optional
from fastapi import UploadFile, File, Form, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from datetime import datetime
import PyPDF2
import pdfplumber
import re
from io import BytesIO

from models import LessonContent, User, UserRole, EducationalContent
from schemas import (
    LessonContentCreate, LessonContentResponse, LessonContentUpdate,
    PDFUploadRequest, LessonContentFilter, ContentGenerationRequest, TextExcerptSelection
)
from database import get_db
from services.gemini_service import gemini_enhancer

# Configure logging
logger = logging.getLogger(__name__)

# Constants
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {'.pdf'}
UPLOAD_DIR = "uploads/pdfs"

# Ensure upload directory exists
os.makedirs(UPLOAD_DIR, exist_ok=True)


def extract_text_from_pdf(pdf_file: UploadFile) -> tuple[str, int]:
    """Extract text from PDF file and return text and word count"""
    try:
        pdf_content = pdf_file.file.read()
        pdf_stream = BytesIO(pdf_content)
        
        # Try pdfplumber first (better for structured text)
        text_content = ""
        with pdfplumber.open(pdf_stream) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_content += page_text + "\n\n"
        
        # If pdfplumber fails, try PyPDF2
        if not text_content.strip():
            pdf_stream.seek(0)
            pdf_reader = PyPDF2.PdfReader(pdf_stream)
            for page in pdf_reader.pages:
                text_content += page.extract_text() + "\n\n"
        
        # Clean and format the text
        cleaned_text = clean_extracted_text(text_content)
        word_count = len(cleaned_text.split())
        
        return cleaned_text, word_count
        
    except Exception as e:
        raise HTTPException(
            status_code=400, 
            detail=f"Error extracting text from PDF: {str(e)}"
        )


def clean_extracted_text(raw_text: str) -> str:
    """Clean and format extracted PDF text"""
    # Remove excessive whitespace
    text = re.sub(r'\n\s*\n', '\n\n', raw_text)
    text = re.sub(r' +', ' ', text)
    
    # Remove page numbers (basic pattern)
    text = re.sub(r'\n\d+\n', '\n', text)
    
    # Remove extra spaces at line beginnings/ends
    lines = [line.strip() for line in text.split('\n')]
    text = '\n'.join(lines)
    
    return text.strip()


def convert_to_markdown(text: str, lesson_title: str) -> str:
    """Convert plain text to structured markdown"""
    lines = text.split('\n')
    markdown_lines = []
    
    # Add main title
    markdown_lines.append(f"# {lesson_title}\n")
    
    for line in lines:
        line = line.strip()
        if not line:
            markdown_lines.append("")
            continue
            
        # Detect headings (basic heuristics)
        if (len(line) < 100 and 
            (line.isupper() or 
             re.match(r'^[A-Z][^.]*$', line) or
             re.match(r'^\d+\.?\d*\s+[A-Z]', line))):
            markdown_lines.append(f"## {line}\n")
        else:
            markdown_lines.append(line)
    
    return '\n'.join(markdown_lines)


def validate_pdf_file(file: UploadFile) -> None:
    """Validate uploaded PDF file"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    
    # Check file extension
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400, 
            detail=f"Only PDF files are allowed. Got: {file_ext}"
        )
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400, 
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
        )


def verify_teacher_access(current_user_id: int, db: Session) -> User:
    """Verify that the current user is a teacher"""
    user = db.query(User).filter(User.id == current_user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.user_type != UserRole.teacher:
        raise HTTPException(
            status_code=403, 
            detail="Only teachers can access lesson content features"
        )
    
    return user


def enhance_content_with_gemini(
    lesson_id: str, 
    raw_text: str, 
    grade: int, 
    subject: str, 
    lesson_title: str,
    chapter_number: Optional[int] = None
):
    """Background task to enhance content using Gemini AI"""
    try:
        from database import SessionLocal
        db = SessionLocal()
        
        # Update status to processing
        lesson = db.query(LessonContent).filter(LessonContent.id == lesson_id).first()
        if lesson:
            lesson.ai_enhancement_status = "processing"
            db.commit()
        
        # Enhance content with Gemini
        enhanced_module = gemini_enhancer.create_student_content_module(
            raw_text=raw_text,
            grade=grade,
            subject=subject,
            lesson_title=lesson_title,
            chapter_number=chapter_number
        )
        
        # Update lesson with enhanced content
        if lesson:
            lesson.enhanced_content = enhanced_module
            lesson.learning_objectives = enhanced_module.get('learning_objectives', [])
            lesson.key_concepts = enhanced_module.get('key_concepts', [])
            lesson.practice_questions = enhanced_module.get('practice_questions', [])
            lesson.difficulty_level = enhanced_module.get('difficulty_level', 'medium')
            lesson.estimated_time = enhanced_module.get('estimated_time', 30)
            lesson.ai_enhancement_status = "completed"
            
            # Update the cleaned_markdown with enhanced version if available
            if 'enhanced_markdown' in enhanced_module:
                lesson.cleaned_markdown = enhanced_module['enhanced_markdown']
            
            db.commit()
            print(f"✅ Enhanced content for lesson: {lesson_title}")
        
        db.close()
        
    except Exception as e:
        print(f"❌ Error enhancing content: {str(e)}")
        # Update status to failed
        try:
            from database import SessionLocal
            db = SessionLocal()
            lesson = db.query(LessonContent).filter(LessonContent.id == lesson_id).first()
            if lesson:
                lesson.ai_enhancement_status = "failed"
                db.commit()
            db.close()
        except:
            pass


# Route functions to be registered with FastAPI app
def create_lesson_content_routes(app):
    """Register all lesson content routes with the FastAPI app"""
    
    @app.post("/lesson-content/upload", response_model=LessonContentResponse)
    async def upload_pdf_lesson(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        grade: int = Form(...),
        subject: str = Form(...),
        lesson_title: str = Form(...),
        chapter_number: Optional[int] = Form(None),
        teacher_id: int = Form(...),  # In real app, get from JWT token
        enhance_with_ai: bool = Form(True),  # New parameter to enable/disable AI enhancement
        db: Session = Depends(get_db)
    ):
        """Upload and process a PDF file to create lesson content with AI enhancement"""
        
        # Verify teacher access
        teacher = verify_teacher_access(teacher_id, db)
        
        # Validate file
        validate_pdf_file(file)
        
        try:
            # Extract text from PDF
            raw_text, word_count = extract_text_from_pdf(file)
            
            if word_count < 50:
                raise HTTPException(
                    status_code=400, 
                    detail="PDF content is too short for meaningful lesson creation"
                )
            
            # Convert to markdown
            cleaned_markdown = convert_to_markdown(raw_text, lesson_title)
            
            # Create lesson content record
            lesson_content = LessonContent(
                id=str(uuid.uuid4()),
                grade=grade,
                subject=subject,
                lesson_title=lesson_title,
                raw_text=raw_text,
                cleaned_markdown=cleaned_markdown,
                word_count=word_count,
                uploaded_by=teacher_id,
                chapter_number=chapter_number,
                pdf_filename=file.filename,
                extraction_status="completed",
                ai_enhancement_status="pending" if enhance_with_ai else "skipped"
            )
            
            db.add(lesson_content)
            db.commit()
            db.refresh(lesson_content)
            
            # Schedule AI enhancement as background task if requested
            if enhance_with_ai:
                background_tasks.add_task(
                    enhance_content_with_gemini,
                    lesson_content.id,
                    raw_text,
                    grade,
                    subject,
                    lesson_title,
                    chapter_number
                )
            
            return lesson_content
            
        except HTTPException:
            raise
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=500, 
                detail=f"Error processing PDF: {str(e)}"
            )
    
    
    @app.post("/lesson-content", response_model=LessonContentResponse)
    async def create_lesson_content(
        lesson_data: LessonContentCreate,
        db: Session = Depends(get_db)
    ):
        """Create lesson content directly (for testing/manual entry)"""
        
        try:
            # Create lesson content record
            lesson_content = LessonContent(
                id=str(uuid.uuid4()),
                grade=lesson_data.grade,
                subject=lesson_data.subject,
                lesson_title=lesson_data.lesson_title,
                raw_text=lesson_data.raw_text,
                cleaned_markdown=lesson_data.cleaned_markdown,
                word_count=len(lesson_data.cleaned_markdown.split()),
                uploaded_by=1,  # Default teacher ID for testing
                chapter_number=lesson_data.chapter_number,
                topic_tags=lesson_data.topic_tags,
                pdf_filename=lesson_data.pdf_filename,
                extraction_status="completed"
            )
            
            db.add(lesson_content)
            db.commit()
            db.refresh(lesson_content)
            
            return lesson_content
            
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=500, 
                detail=f"Error creating lesson content: {str(e)}"
            )
    
    
    @app.get("/lesson-content", response_model=List[LessonContentResponse])
    async def list_lesson_content(
        grade: Optional[int] = None,
        subject: Optional[str] = None,
        chapter_number: Optional[int] = None,
        search_query: Optional[str] = None,
        teacher_id: int = 1,  # In real app, get from JWT token
        limit: int = 20,
        offset: int = 0,
        db: Session = Depends(get_db)
    ):
        """Get list of lesson content with optional filtering"""
        
        # Verify teacher access
        verify_teacher_access(teacher_id, db)
        
        query = db.query(LessonContent)
        
        # Apply filters
        if grade:
            query = query.filter(LessonContent.grade == grade)
        
        if subject:
            query = query.filter(LessonContent.subject.ilike(f"%{subject}%"))
        
        if chapter_number:
            query = query.filter(LessonContent.chapter_number == chapter_number)
        
        if search_query:
            query = query.filter(
                or_(
                    LessonContent.lesson_title.ilike(f"%{search_query}%"),
                    LessonContent.subject.ilike(f"%{search_query}%"),
                    LessonContent.cleaned_markdown.ilike(f"%{search_query}%")
                )
            )
        
        # Order by creation date (newest first)
        query = query.order_by(LessonContent.created_at.desc())
        
        # Apply pagination
        lessons = query.offset(offset).limit(limit).all()
        
        return lessons
    
    
    @app.get("/lesson-content/{lesson_id}", response_model=LessonContentResponse)
    async def get_lesson_content(
        lesson_id: str,
        teacher_id: int = 1,  # In real app, get from JWT token
        db: Session = Depends(get_db)
    ):
        """Get specific lesson content by ID"""
        
        # Verify teacher access
        verify_teacher_access(teacher_id, db)
        
        lesson = db.query(LessonContent).filter(LessonContent.id == lesson_id).first()
        if not lesson:
            raise HTTPException(status_code=404, detail="Lesson content not found")
        
        return lesson
    
    
    @app.put("/lesson-content/{lesson_id}", response_model=LessonContentResponse)
    async def update_lesson_content(
        lesson_id: str,
        lesson_update: LessonContentUpdate,
        teacher_id: int = 1,  # In real app, get from JWT token
        db: Session = Depends(get_db)
    ):
        """Update lesson content"""
        
        # Verify teacher access
        verify_teacher_access(teacher_id, db)
        
        lesson = db.query(LessonContent).filter(LessonContent.id == lesson_id).first()
        if not lesson:
            raise HTTPException(status_code=404, detail="Lesson content not found")
        
        # Check if teacher owns this content
        if lesson.uploaded_by != teacher_id:
            raise HTTPException(
                status_code=403, 
                detail="You can only update your own lesson content"
            )
        
        # Update fields
        update_data = lesson_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(lesson, field, value)
        
        # Update word count if markdown changed
        if 'cleaned_markdown' in update_data:
            lesson.word_count = len(lesson.cleaned_markdown.split())
        
        db.commit()
        db.refresh(lesson)
        
        return lesson
    
    
    @app.delete("/lesson-content/{lesson_id}")
    async def delete_lesson_content(
        lesson_id: str,
        teacher_id: int = 1,  # In real app, get from JWT token
        db: Session = Depends(get_db)
    ):
        """Delete lesson content"""
        
        # Verify teacher access
        verify_teacher_access(teacher_id, db)
        
        lesson = db.query(LessonContent).filter(LessonContent.id == lesson_id).first()
        if not lesson:
            raise HTTPException(status_code=404, detail="Lesson content not found")
        
        # Check if teacher owns this content
        if lesson.uploaded_by != teacher_id:
            raise HTTPException(
                status_code=403, 
                detail="You can only delete your own lesson content"
            )
        
        db.delete(lesson)
        db.commit()
        
        return JSONResponse(
            status_code=200,
            content={"message": "Lesson content deleted successfully"}
        )
    
    
    @app.get("/lesson-content/stats/summary")
    async def get_lesson_content_stats(
        teacher_id: int = 1,  # In real app, get from JWT token
        db: Session = Depends(get_db)
    ):
        """Get summary statistics for lesson content"""
        
        # Verify teacher access
        verify_teacher_access(teacher_id, db)
        
        # Get basic stats
        total_lessons = db.query(func.count(LessonContent.id)).scalar()
        total_by_teacher = db.query(func.count(LessonContent.id)).filter(
            LessonContent.uploaded_by == teacher_id
        ).scalar()
        
        # Get grade distribution
        grade_stats = db.query(
            LessonContent.grade,
            func.count(LessonContent.id).label('count')
        ).group_by(LessonContent.grade).all()
        
        # Get subject distribution
        subject_stats = db.query(
            LessonContent.subject,
            func.count(LessonContent.id).label('count')
        ).group_by(LessonContent.subject).all()
        
        return {
            "total_lessons": total_lessons,
            "lessons_by_teacher": total_by_teacher,
            "grade_distribution": [{"grade": g, "count": c} for g, c in grade_stats],
            "subject_distribution": [{"subject": s, "count": c} for s, c in subject_stats]
        }


def get_lesson_by_content_similarity(app):
    """Add endpoint to find similar lessons based on content"""
    
    @app.post("/lesson-content/find-similar")
    async def find_similar_lessons(
        search_text: str = Form(...),
        grade: Optional[int] = Form(None),
        subject: Optional[str] = Form(None),
        teacher_id: int = 1,  # In real app, get from JWT token
        limit: int = 5,
        db: Session = Depends(get_db)
    ):
        """Find lessons with similar content using text matching"""
        
        # Verify teacher access
        verify_teacher_access(teacher_id, db)
        
        query = db.query(LessonContent)
        
        # Apply filters
        if grade:
            query = query.filter(LessonContent.grade == grade)
        if subject:
            query = query.filter(LessonContent.subject.ilike(f"%{subject}%"))
        
        # Simple text similarity using LIKE (for SQLite compatibility)
        search_words = search_text.lower().split()
        if search_words:
            conditions = []
            for word in search_words[:5]:  # Limit to first 5 words
                conditions.append(LessonContent.cleaned_markdown.ilike(f"%{word}%"))
            query = query.filter(or_(*conditions))
        
        lessons = query.order_by(LessonContent.created_at.desc()).limit(limit).all()
        
        return lessons


def create_educational_content_endpoints(app):
    """Add educational content generation endpoints"""
    
    @app.post("/educational-content/generate")
    async def generate_educational_content(
        request: ContentGenerationRequest,
        teacher_id: int = 1,  # In real app, get from JWT token
        db: Session = Depends(get_db),
        background_tasks: BackgroundTasks = BackgroundTasks()
    ):
        """Generate enhanced educational content from PDF excerpt and teacher instructions"""
        
        # Verify teacher access
        verify_teacher_access(teacher_id, db)
        
        # Get the lesson content
        lesson_content = db.query(LessonContent).filter(
            LessonContent.id == request.lesson_content_id
        ).first()
        
        if not lesson_content:
            raise HTTPException(
                status_code=404,
                detail="Lesson content not found"
            )
        
        # Create educational content record
        educational_content = EducationalContent(
            id=str(uuid.uuid4()),
            lesson_content_id=request.lesson_content_id,
            teacher_id=teacher_id,
            pdf_text_excerpt=request.selected_text_excerpt,
            human_additional_text=request.additional_instructions,
            content_title=request.content_title,
            grade=lesson_content.grade,
            subject=lesson_content.subject,
            bloom_level=request.bloom_level,
            generation_status="processing",
            content_data={}
        )
        
        db.add(educational_content)
        db.commit()
        db.refresh(educational_content)
        
        # Generate content in the background
        background_tasks.add_task(
            _generate_content_background,
            educational_content.id,
            request.selected_text_excerpt or lesson_content.raw_text[:2000],
            request.additional_instructions or "",
            lesson_content.grade,
            lesson_content.subject,
            request.content_title,
            request.bloom_level,
            None  # Pass None instead of db session
        )
        
        return {
            "id": educational_content.id,
            "status": "processing",
            "message": "Content generation started. Check status using the content ID."
        }
    
    
    @app.get("/educational-content/{content_id}")
    async def get_educational_content(
        content_id: str,
        db: Session = Depends(get_db)
    ):
        """Get educational content by ID"""
        
        content = db.query(EducationalContent).filter(
            EducationalContent.id == content_id
        ).first()
        
        if not content:
            raise HTTPException(
                status_code=404,
                detail="Educational content not found"
            )
        
        return content
    
    
    @app.get("/educational-content/lesson/{lesson_content_id}")
    async def get_educational_content_by_lesson(
        lesson_content_id: str,
        teacher_id: int = 1,  # In real app, get from JWT token
        db: Session = Depends(get_db)
    ):
        """Get all educational content for a specific lesson"""
        
        contents = db.query(EducationalContent).filter(
            EducationalContent.lesson_content_id == lesson_content_id
        ).all()
        
        return contents
    
    
    @app.get("/educational-content/{content_id}/status")
    async def get_content_generation_status(
        content_id: str,
        db: Session = Depends(get_db)
    ):
        """Get the status of content generation"""
        
        content = db.query(EducationalContent).filter(
            EducationalContent.id == content_id
        ).first()
        
        if not content:
            raise HTTPException(
                status_code=404,
                detail="Educational content not found"
            )
        
        return {
            "id": content.id,
            "status": content.generation_status,
            "title": content.content_title,
            "created_at": content.created_at,
            "updated_at": content.updated_at
        }


async def _generate_content_background(
    content_id: str,
    pdf_text: str,
    additional_text: str,
    grade: int,
    subject: str,
    title: str,
    bloom_level: str,
    _: None  # Placeholder for consistency
):
    """Background task to generate educational content using Gemini AI"""
    
    try:
        # Generate content using Gemini
        enhanced_content = gemini_enhancer.create_enhanced_educational_content(
            pdf_text=pdf_text,
            additional_human_text=additional_text,
            grade=grade,
            subject=subject,
            lesson_title=title,
            bloom_level=bloom_level
        )
        
        # Create new session for this background task
        from database import SessionLocal
        db = SessionLocal()
        
        try:
            # Update the database record
            content = db.query(EducationalContent).filter(
                EducationalContent.id == content_id
            ).first()
            
            if content:
                content.content_data = enhanced_content
                content.content_summary = enhanced_content.get('summary', '')
                content.generation_status = "completed"
                content.updated_at = datetime.utcnow()
                
                db.commit()
        finally:
            db.close()
        
    except Exception as e:
        logger.error(f"Error generating educational content: {str(e)}")
        
        # Create new session for error handling
        from database import SessionLocal
        db = SessionLocal()
        
        try:
            # Update status to failed
            content = db.query(EducationalContent).filter(
                EducationalContent.id == content_id
            ).first()
            
            if content:
                content.generation_status = "failed"
                content.updated_at = datetime.utcnow()
                db.commit()
        finally:
            db.close()


def get_text_excerpt_endpoints(app):
    """Add endpoints for text excerpt selection"""
    
    @app.post("/lesson-content/{lesson_id}/excerpt")
    async def extract_text_excerpt(
        lesson_id: str,
        selection: TextExcerptSelection,
        db: Session = Depends(get_db)
    ):
        """Extract a specific text excerpt from lesson content"""
        
        lesson = db.query(LessonContent).filter(
            LessonContent.id == lesson_id
        ).first()
        
        if not lesson:
            raise HTTPException(
                status_code=404,
                detail="Lesson content not found"
            )
        
        # Validate selection bounds
        full_text = lesson.raw_text
        if (selection.start_position < 0 or 
            selection.end_position > len(full_text) or
            selection.start_position >= selection.end_position):
            raise HTTPException(
                status_code=400,
                detail="Invalid text selection bounds"
            )
        
        # Extract the selected text
        extracted_text = full_text[selection.start_position:selection.end_position]
        
        # Verify the extracted text matches the provided selection
        if extracted_text.strip() != selection.selected_text.strip():
            raise HTTPException(
                status_code=400,
                detail="Selected text does not match the provided excerpt"
            )
        
        return {
            "lesson_id": lesson_id,
            "selected_text": extracted_text,
            "word_count": len(extracted_text.split()),
            "character_count": len(extracted_text)
        }
