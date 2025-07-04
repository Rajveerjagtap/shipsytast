"""
Admin endpoints for PDF ingestion and background task management
"""
import os
import uuid
import tempfile
import logging
from typing import List, Optional, Dict, Any
from fastapi import UploadFile, File, Form, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime
from pathlib import Path

from models import LessonContent, User, UserRole
from schemas import (
    LessonContentCreate, LessonContentResponse, LessonContentUpdate,
    PDFUploadRequest, LessonContentFilter
)
from database import get_db
from services.pdf_ingestion import NCERTIngestionService
from services.background_tasks import BackgroundTaskManager, TaskStatus

# Configure logging
logger = logging.getLogger(__name__)

# Import utility functions
try:
    from services.background_tasks import get_active_tasks, get_worker_stats
except ImportError:
    # Define fallback functions if imports fail
    def get_active_tasks():
        return []
    
    def get_worker_stats():
        return {'error': 'Background tasks not available'}

# Constants
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {'.pdf'}
UPLOAD_DIR = "uploads/pdfs"

# Ensure upload directory exists
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Initialize services
task_manager = BackgroundTaskManager()
ingestion_service = NCERTIngestionService()


def verify_admin_access(current_user_id: int, db: Session) -> User:
    """Verify that the current user has admin/teacher access"""
    user = db.query(User).filter(User.id == current_user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.user_type not in [UserRole.teacher, UserRole.admin]:
        raise HTTPException(
            status_code=403, 
            detail="Only teachers and admins can access ingestion features"
        )
    
    return user


def validate_pdf_upload(file: UploadFile) -> None:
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


async def save_uploaded_file(file: UploadFile) -> str:
    """Save uploaded file to temporary location and return path"""
    # Create unique filename
    file_id = str(uuid.uuid4())
    file_ext = os.path.splitext(file.filename)[1]
    temp_filename = f"{file_id}{file_ext}"
    temp_filepath = os.path.join(UPLOAD_DIR, temp_filename)
    
    try:
        # Save file
        with open(temp_filepath, "wb") as temp_file:
            content = await file.read()
            temp_file.write(content)
        
        return temp_filepath
    except Exception as e:
        logger.error(f"Error saving uploaded file: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail=f"Error saving uploaded file: {str(e)}"
        )


def create_admin_ingestion_routes(app):
    """Register admin PDF ingestion routes with the FastAPI app"""
    
    @app.post("/admin/pdf-ingestion/upload-async")
    async def upload_pdf_async(
        file: UploadFile = File(...),
        grade: int = Form(...),
        subject: str = Form(...),
        lesson_title: str = Form(...),
        chapter_number: Optional[int] = Form(None),
        teacher_id: int = Form(...),  # In production, get from JWT token
        preferred_engine: Optional[str] = Form("pymupdf"),
        background_tasks: BackgroundTasks = BackgroundTasks(),
        db: Session = Depends(get_db)
    ):
        """Upload PDF and process it asynchronously using background tasks"""
        
        # Verify admin/teacher access
        teacher = verify_admin_access(teacher_id, db)
        
        # Validate file
        validate_pdf_upload(file)
        
        try:
            # Save uploaded file
            temp_filepath = await save_uploaded_file(file)
            
            # Submit background task
            task_result = task_manager.submit_pdf_processing_task(
                file_path=temp_filepath,
                grade=grade,
                subject=subject,
                lesson_title=lesson_title,
                teacher_id=teacher_id,
                chapter_number=chapter_number,
                pdf_filename=file.filename,
                preferred_engine=preferred_engine
            )
            
            return JSONResponse(
                status_code=202,  # Accepted
                content={
                    "message": "PDF uploaded and processing started",
                    "task_id": task_result.get("task_id"),
                    "status": task_result.get("status", "PENDING"),
                    "estimated_completion": "2-5 minutes"
                }
            )
            
        except Exception as e:
            logger.error(f"Error processing PDF upload: {str(e)}")
            raise HTTPException(
                status_code=500, 
                detail=f"Error processing PDF upload: {str(e)}"
            )
    
    
    @app.post("/admin/pdf-ingestion/upload-sync", response_model=LessonContentResponse)
    async def upload_pdf_sync(
        file: UploadFile = File(...),
        grade: int = Form(...),
        subject: str = Form(...),
        lesson_title: str = Form(...),
        chapter_number: Optional[int] = Form(None),
        teacher_id: int = Form(...),  # In production, get from JWT token
        preferred_engine: Optional[str] = Form("pymupdf"),
        db: Session = Depends(get_db)
    ):
        """Upload PDF and process it synchronously (for testing/small files)"""
        
        # Verify admin/teacher access
        teacher = verify_admin_access(teacher_id, db)
        
        # Validate file
        validate_pdf_upload(file)
        
        try:
            # Save uploaded file
            temp_filepath = await save_uploaded_file(file)
            
            # Process synchronously
            try:
                # Read file content for processing
                with open(temp_filepath, 'rb') as f:
                    file_content = f.read()
                
                # Create lesson content using ingestion service
                lesson_content = ingestion_service.create_lesson_content_from_pdf(
                    pdf_content=file_content,
                    grade=grade,
                    subject=subject,
                    lesson_title=lesson_title,
                    teacher_id=teacher_id,
                    chapter_number=chapter_number,
                    pdf_filename=file.filename,
                    preferred_engine=preferred_engine
                )
                
                return lesson_content
                
            finally:
                # Clean up temporary file
                if os.path.exists(temp_filepath):
                    os.remove(temp_filepath)
            
        except Exception as e:
            logger.error(f"Error processing PDF synchronously: {str(e)}")
            raise HTTPException(
                status_code=500, 
                detail=f"Error processing PDF: {str(e)}"
            )
    
    
    @app.get("/admin/pdf-ingestion/task-status/{task_id}")
    async def get_task_status(
        task_id: str,
        teacher_id: int = 1,  # In production, get from JWT token
        db: Session = Depends(get_db)
    ):
        """Get the status of a background PDF processing task"""
        
        # Verify admin/teacher access
        verify_admin_access(teacher_id, db)
        
        try:
            task_status = task_manager.get_task_status(task_id)
            return task_status
            
        except Exception as e:
            logger.error(f"Error getting task status: {str(e)}")
            raise HTTPException(
                status_code=500, 
                detail=f"Error getting task status: {str(e)}"
            )
    
    
    @app.post("/admin/pdf-ingestion/bulk-upload")
    async def bulk_upload_pdfs(
        files: List[UploadFile] = File(...),
        grades: List[int] = Form(...),
        subjects: List[str] = Form(...),
        lesson_titles: List[str] = Form(...),
        chapter_numbers: Optional[List[int]] = Form(None),
        teacher_id: int = Form(...),  # In production, get from JWT token
        preferred_engine: Optional[str] = Form("pymupdf"),
        db: Session = Depends(get_db)
    ):
        """Bulk upload multiple PDFs for processing"""
        
        # Verify admin/teacher access
        teacher = verify_admin_access(teacher_id, db)
        
        # Validate input lengths match
        if not (len(files) == len(grades) == len(subjects) == len(lesson_titles)):
            raise HTTPException(
                status_code=400,
                detail="Number of files, grades, subjects, and titles must match"
            )
        
        if chapter_numbers and len(chapter_numbers) != len(files):
            raise HTTPException(
                status_code=400,
                detail="If provided, chapter_numbers length must match files length"
            )
        
        task_results = []
        
        for i, file in enumerate(files):
            try:
                # Validate each file
                validate_pdf_upload(file)
                
                # Save uploaded file
                temp_filepath = await save_uploaded_file(file)
                
                # Submit background task
                chapter_num = chapter_numbers[i] if chapter_numbers else None
                task_result = task_manager.submit_pdf_processing_task(
                    file_path=temp_filepath,
                    grade=grades[i],
                    subject=subjects[i],
                    lesson_title=lesson_titles[i],
                    teacher_id=teacher_id,
                    chapter_number=chapter_num,
                    pdf_filename=file.filename,
                    preferred_engine=preferred_engine
                )
                
                task_results.append({
                    "filename": file.filename,
                    "task_id": task_result.get("task_id"),
                    "status": "submitted"
                })
                
            except Exception as e:
                logger.error(f"Error processing file {file.filename}: {str(e)}")
                task_results.append({
                    "filename": file.filename,
                    "error": str(e),
                    "status": "failed"
                })
        
        return JSONResponse(
            status_code=202,
            content={
                "message": f"Bulk upload initiated for {len(files)} files",
                "tasks": task_results,
                "total_files": len(files),
                "successful_submissions": len([t for t in task_results if "task_id" in t])
            }
        )
    
    
    @app.get("/admin/pdf-ingestion/processing-status")
    async def get_processing_status(
        teacher_id: int = 1,  # In production, get from JWT token
        db: Session = Depends(get_db)
    ):
        """Get overall processing status and statistics"""
        
        # Verify admin/teacher access
        verify_admin_access(teacher_id, db)
        
        try:
            status_info = task_manager.get_processing_status()
            return status_info
            
        except Exception as e:
            logger.error(f"Error getting processing status: {str(e)}")
            raise HTTPException(
                status_code=500, 
                detail=f"Error getting processing status: {str(e)}"
            )
    
    
    @app.post("/admin/pdf-ingestion/cancel-task/{task_id}")
    async def cancel_task(
        task_id: str,
        teacher_id: int = 1,  # In production, get from JWT token
        db: Session = Depends(get_db)
    ):
        """Cancel a running background task"""
        
        # Verify admin/teacher access
        verify_admin_access(teacher_id, db)
        
        try:
            result = task_manager.cancel_task(task_id)
            return result
            
        except Exception as e:
            logger.error(f"Error canceling task: {str(e)}")
            raise HTTPException(
                status_code=500, 
                detail=f"Error canceling task: {str(e)}"
            )
    
    
    @app.get("/admin/pdf-ingestion/engines")
    async def get_available_engines(
        teacher_id: int = 1,  # In production, get from JWT token
        db: Session = Depends(get_db)
    ):
        """Get list of available PDF processing engines"""
        
        # Verify admin/teacher access
        verify_admin_access(teacher_id, db)
        
        engines = ingestion_service.get_available_engines()
        return {
            "available_engines": engines,
            "recommended_engine": "pymupdf",
            "engine_info": {
                "pymupdf": "Fast and accurate, good for most PDFs",
                "pdfplumber": "Better for tables and structured data",
                "pypdf2": "Fallback option, basic text extraction"
            }
        }
    
    
    @app.post("/admin/pdf-ingestion/test-extraction")
    async def test_pdf_extraction(
        file: UploadFile = File(...),
        preferred_engine: Optional[str] = Form("pymupdf"),
        teacher_id: int = Form(...),  # In production, get from JWT token
        db: Session = Depends(get_db)
    ):
        """Test PDF text extraction without saving to database"""
        
        # Verify admin/teacher access
        verify_admin_access(teacher_id, db)
        
        # Validate file
        validate_pdf_upload(file)
        
        try:
            # Read file content
            content = await file.read()
            
            # Test extraction
            extraction_result = ingestion_service.extract_text_from_pdf_content(
                pdf_content=content,
                preferred_engine=preferred_engine
            )
            
            return {
                "filename": file.filename,
                "engine_used": extraction_result["engine_used"],
                "word_count": extraction_result["word_count"],
                "character_count": len(extraction_result["raw_text"]),
                "text_preview": extraction_result["raw_text"][:500] + "..." if len(extraction_result["raw_text"]) > 500 else extraction_result["raw_text"],
                "extraction_successful": extraction_result["word_count"] > 0
            }
            
        except Exception as e:
            logger.error(f"Error testing PDF extraction: {str(e)}")
            raise HTTPException(
                status_code=500, 
                detail=f"Error testing PDF extraction: {str(e)}"
            )
