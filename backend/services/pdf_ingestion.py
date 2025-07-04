"""
PDF Ingestion Service for NCERT Educational Content
Supports multiple PDF processing engines and background task processing
"""
import os
import uuid
import logging
import tempfile
import asyncio
from typing import List, Optional, Dict, Tuple, Union
from pathlib import Path
from datetime import datetime
from io import BytesIO

# PDF Processing Libraries
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False

# Text Processing
try:
    import markdownify
    from bs4 import BeautifulSoup
    MARKDOWNIFY_AVAILABLE = True
except ImportError:
    MARKDOWNIFY_AVAILABLE = False

import re
from sqlalchemy.orm import Session
from fastapi import UploadFile, HTTPException
from database import get_db, SessionLocal
from models import LessonContent, User, UserRole

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Constants
MAX_CONTENT_WORDS = 1500
PREFERRED_PAGES = 3
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
SUPPORTED_FORMATS = ['.pdf']
UPLOAD_DIR = Path("uploads/ncert_pdfs")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

class PDFProcessor:
    """Unified PDF processing class supporting multiple engines"""
    
    def __init__(self):
        self.engines = []
        if PYMUPDF_AVAILABLE:
            self.engines.append('pymupdf')
        if PDFPLUMBER_AVAILABLE:
            self.engines.append('pdfplumber')
        if PYPDF2_AVAILABLE:
            self.engines.append('pypdf2')
        
        if not self.engines:
            raise RuntimeError("No PDF processing engines available. Install PyMuPDF, pdfplumber, or PyPDF2")
        
        logger.info(f"Available PDF engines: {self.engines}")
    
    def extract_text_with_pymupdf(self, pdf_path: str, max_pages: int = PREFERRED_PAGES) -> Tuple[str, Dict]:
        """Extract text using PyMuPDF (fastest and most reliable)"""
        try:
            doc = fitz.open(pdf_path)
            text_content = ""
            metadata = {
                'total_pages': len(doc),
                'processed_pages': min(max_pages, len(doc)),
                'engine': 'pymupdf',
                'has_images': False,
                'has_tables': False
            }
            
            for page_num in range(min(max_pages, len(doc))):
                page = doc[page_num]
                
                # Extract text
                page_text = page.get_text()
                
                # Check for images and tables (basic detection)
                if page.get_images():
                    metadata['has_images'] = True
                
                # Basic table detection by looking for aligned text
                blocks = page.get_text("dict")
                if self._detect_tables_in_blocks(blocks):
                    metadata['has_tables'] = True
                
                text_content += f"\\n\\n--- Page {page_num + 1} ---\\n\\n"
                text_content += page_text
            
            doc.close()
            return text_content, metadata
            
        except Exception as e:
            logger.error(f"PyMuPDF extraction failed: {e}")
            raise
    
    def extract_text_with_pdfplumber(self, pdf_path: str, max_pages: int = PREFERRED_PAGES) -> Tuple[str, Dict]:
        """Extract text using pdfplumber (good for tables)"""
        try:
            text_content = ""
            metadata = {
                'engine': 'pdfplumber',
                'has_tables': False,
                'tables_extracted': 0
            }
            
            with pdfplumber.open(pdf_path) as pdf:
                metadata['total_pages'] = len(pdf.pages)
                metadata['processed_pages'] = min(max_pages, len(pdf.pages))
                
                for page_num in range(min(max_pages, len(pdf.pages))):
                    page = pdf.pages[page_num]
                    
                    # Extract regular text
                    page_text = page.extract_text() or ""
                    
                    # Extract tables if present
                    tables = page.extract_tables()
                    if tables:
                        metadata['has_tables'] = True
                        metadata['tables_extracted'] += len(tables)
                        
                        for table in tables:
                            table_md = self._convert_table_to_markdown(table)
                            page_text += f"\\n\\n{table_md}\\n\\n"
                    
                    text_content += f"\\n\\n--- Page {page_num + 1} ---\\n\\n"
                    text_content += page_text
            
            return text_content, metadata
            
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {e}")
            raise
    
    def extract_text_with_pypdf2(self, pdf_path: str, max_pages: int = PREFERRED_PAGES) -> Tuple[str, Dict]:
        """Extract text using PyPDF2 (fallback option)"""
        try:
            text_content = ""
            metadata = {'engine': 'pypdf2'}
            
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                metadata['total_pages'] = len(pdf_reader.pages)
                metadata['processed_pages'] = min(max_pages, len(pdf_reader.pages))
                
                for page_num in range(min(max_pages, len(pdf_reader.pages))):
                    page = pdf_reader.pages[page_num]
                    page_text = page.extract_text()
                    
                    text_content += f"\\n\\n--- Page {page_num + 1} ---\\n\\n"
                    text_content += page_text
            
            return text_content, metadata
            
        except Exception as e:
            logger.error(f"PyPDF2 extraction failed: {e}")
            raise
    
    def _detect_tables_in_blocks(self, blocks: Dict) -> bool:
        """Basic table detection in PyMuPDF blocks"""
        if not blocks or 'blocks' not in blocks:
            return False
        
        # Look for patterns indicating tabular data
        for block in blocks['blocks']:
            if 'lines' in block:
                for line in block['lines']:
                    if 'spans' in line and len(line['spans']) > 3:
                        # Multiple spans in a line might indicate columns
                        return True
        return False
    
    def _convert_table_to_markdown(self, table: List[List[str]]) -> str:
        """Convert extracted table to markdown format"""
        if not table or not table[0]:
            return ""
        
        md_table = ""
        
        # Header row
        header = table[0]
        md_table += "| " + " | ".join(str(cell or "") for cell in header) + " |\\n"
        
        # Separator row
        md_table += "| " + " | ".join("---" for _ in header) + " |\\n"
        
        # Data rows
        for row in table[1:]:
            md_table += "| " + " | ".join(str(cell or "") for cell in row) + " |\\n"
        
        return md_table
    
    def extract_text(self, pdf_path: str, preferred_engine: str = None, max_pages: int = PREFERRED_PAGES) -> Tuple[str, Dict]:
        """Extract text using the best available engine"""
        engines_to_try = [preferred_engine] if preferred_engine in self.engines else self.engines
        
        for engine in engines_to_try:
            try:
                if engine == 'pymupdf' and PYMUPDF_AVAILABLE:
                    return self.extract_text_with_pymupdf(pdf_path, max_pages)
                elif engine == 'pdfplumber' and PDFPLUMBER_AVAILABLE:
                    return self.extract_text_with_pdfplumber(pdf_path, max_pages)
                elif engine == 'pypdf2' and PYPDF2_AVAILABLE:
                    return self.extract_text_with_pypdf2(pdf_path, max_pages)
            except Exception as e:
                logger.warning(f"Engine {engine} failed: {e}")
                continue
        
        raise RuntimeError("All PDF processing engines failed")
    
    def extract_text_from_pdf_content(
        self,
        pdf_content: bytes,
        preferred_engine: str = None,
        max_pages: int = PREFERRED_PAGES
    ) -> Dict:
        """Extract text from PDF content bytes without saving to file"""
        
        # Create temporary file from content
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
            temp_file.write(pdf_content)
            temp_path = temp_file.name
        
        try:
            # Extract text using temporary file
            raw_text, metadata = self.extract_text(
                temp_path,
                preferred_engine=preferred_engine,
                max_pages=max_pages
            )
            
            # Clean text
            cleaned_text = TextProcessor.clean_raw_text(raw_text)
            word_count = len(cleaned_text.split())
            
            return {
                'raw_text': cleaned_text,
                'word_count': word_count,
                'engine_used': metadata.get('engine', 'unknown'),
                'pages_processed': metadata.get('processed_pages', 0),
                'total_pages': metadata.get('total_pages', 0)
            }
            
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_path)
            except:
                pass
    
    def create_lesson_content_from_pdf(
        self,
        pdf_content: bytes,
        grade: int,
        subject: str,
        lesson_title: str,
        teacher_id: int,
        chapter_number: Optional[int] = None,
        pdf_filename: Optional[str] = None,
        preferred_engine: str = None
    ) -> LessonContent:
        """Create lesson content from PDF content bytes"""
        
        # Extract and process text
        extraction_result = self.extract_text_from_pdf_content(
            pdf_content=pdf_content,
            preferred_engine=preferred_engine
        )
        
        if extraction_result['word_count'] < 50:
            raise ValueError("PDF content is too short for meaningful lesson creation")
        
        # Limit text to maximum words
        raw_text = extraction_result['raw_text']
        limited_text = self.text_processor.limit_words(raw_text, MAX_CONTENT_WORDS)
        
        # Convert to markdown
        markdown_content = self.text_processor.convert_to_markdown(limited_text, lesson_title)
        
        # Extract topic tags
        topic_tags = self._extract_topic_tags(limited_text, subject)
        
        # Create page range info
        page_range = f"1-{extraction_result['pages_processed']}" if extraction_result['pages_processed'] > 0 else None
        
        # Create lesson content record
        return self.create_lesson_content(
            grade=grade,
            subject=subject,
            lesson_title=lesson_title,
            raw_text=limited_text,
            cleaned_markdown=markdown_content,
            word_count=len(limited_text.split()),
            teacher_id=teacher_id,
            chapter_number=chapter_number,
            topic_tags=topic_tags,
            pdf_filename=pdf_filename,
            page_range=page_range,
            extraction_status="completed"
        )
    
class TextProcessor:
    """Advanced text cleaning and markdown conversion"""
    
    @staticmethod
    def clean_raw_text(text: str) -> str:
        """Clean raw extracted text"""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = re.sub(r'\\n\\s*\\n\\s*\\n+', '\\n\\n', text)
        text = re.sub(r' +', ' ', text)
        text = re.sub(r'\\t+', ' ', text)
        
        # Remove page numbers and headers/footers (common patterns)
        text = re.sub(r'\\n\\s*\\d+\\s*\\n', '\\n', text)  # Standalone page numbers
        text = re.sub(r'\\n\\s*Page \\d+.*?\\n', '\\n', text, flags=re.IGNORECASE)
        
        # Remove common PDF artifacts
        text = re.sub(r'\\n\\s*---\\s*Page \\d+\\s*---\\s*\\n', '\\n\\n', text)
        text = re.sub(r'\\f', '\\n', text)  # Form feed characters
        
        # Fix common OCR errors in NCERT books
        text = re.sub(r'\\bl\\b', 'I', text)  # Common OCR error
        text = re.sub(r'\\b0\\b(?=\\D)', 'O', text)  # Zero to O
        
        # Clean up lines
        lines = []
        for line in text.split('\\n'):
            line = line.strip()
            if line and len(line) > 2:  # Skip very short lines
                lines.append(line)
            elif line == "":
                lines.append("")  # Preserve paragraph breaks
        
        return '\\n'.join(lines).strip()
    
    @staticmethod
    def limit_words(text: str, max_words: int = MAX_CONTENT_WORDS) -> str:
        """Limit text to specified number of words"""
        words = text.split()
        if len(words) <= max_words:
            return text
        
        # Find a good breaking point near the word limit
        limited_words = words[:max_words]
        
        # Try to end at a sentence
        for i in range(len(limited_words) - 1, max(0, len(limited_words) - 50), -1):
            if limited_words[i].endswith(('.', '!', '?')):
                return ' '.join(limited_words[:i + 1])
        
        # Try to end at a paragraph (double newline)
        text_limited = ' '.join(limited_words)
        last_para = text_limited.rfind('\\n\\n')
        if last_para > len(text_limited) * 0.8:  # If close to the end
            return text_limited[:last_para]
        
        return ' '.join(limited_words)
    
    @staticmethod
    def convert_to_markdown(text: str, title: str = "") -> str:
        """Convert cleaned text to structured markdown"""
        if not text:
            return ""
        
        lines = text.split('\\n')
        markdown_lines = []
        
        # Add title if provided
        if title:
            markdown_lines.append(f"# {title}\\n")
        
        in_list = False
        for i, line in enumerate(lines):
            line = line.strip()
            
            if not line:
                if in_list:
                    in_list = False
                markdown_lines.append("")
                continue
            
            # Detect headings (various patterns)
            if TextProcessor._is_heading(line, i, lines):
                if in_list:
                    in_list = False
                level = TextProcessor._get_heading_level(line)
                markdown_lines.append(f"{'#' * level} {line}\\n")
            
            # Detect lists
            elif TextProcessor._is_list_item(line):
                if not in_list:
                    in_list = True
                    if markdown_lines and markdown_lines[-1] != "":
                        markdown_lines.append("")
                markdown_lines.append(f"- {TextProcessor._clean_list_item(line)}")
            
            # Detect numbered lists
            elif TextProcessor._is_numbered_list(line):
                if not in_list:
                    in_list = True
                    if markdown_lines and markdown_lines[-1] != "":
                        markdown_lines.append("")
                num_match = re.match(r'^(\\d+)[.)\\s]+(.+)', line)
                if num_match:
                    markdown_lines.append(f"{num_match.group(1)}. {num_match.group(2)}")
            
            # Regular paragraph
            else:
                if in_list:
                    in_list = False
                    markdown_lines.append("")
                markdown_lines.append(line)
        
        return '\\n'.join(markdown_lines)
    
    @staticmethod
    def _is_heading(line: str, index: int, all_lines: List[str]) -> bool:
        """Detect if a line is a heading"""
        if len(line) > 100:  # Too long to be a heading
            return False
        
        # Chapter/section patterns
        patterns = [
            r'^chapter\\s+\\d+',
            r'^\\d+\\.\\d+\\s+',  # 1.1, 2.3, etc.
            r'^\\d+\\s+[A-Z]',    # 1 Introduction
            r'^[A-Z][^.!?]*$',    # All caps or title case without punctuation
            r'^[A-Z].*?[A-Z].*$', # Multiple capital letters
        ]
        
        for pattern in patterns:
            if re.match(pattern, line, re.IGNORECASE):
                return True
        
        # Check if next line is empty (common heading pattern)
        if index + 1 < len(all_lines) and not all_lines[index + 1].strip():
            if len(line) < 80 and line[0].isupper():
                return True
        
        return False
    
    @staticmethod
    def _get_heading_level(line: str) -> int:
        """Determine heading level"""
        if re.match(r'^chapter', line, re.IGNORECASE):
            return 1
        elif re.match(r'^\\d+\\.\\d+', line):
            return 3
        elif re.match(r'^\\d+\\s+', line):
            return 2
        else:
            return 2
    
    @staticmethod
    def _is_list_item(line: str) -> bool:
        """Detect list items"""
        patterns = [
            r'^[•·▪▫◦‣⁃]\\s+',  # Bullet points
            r'^[-*+]\\s+',      # Dashes and asterisks
            r'^\\([a-z]\\)\\s+', # (a), (b), (c)
            r'^[a-z]\\)\\s+',    # a), b), c)
        ]
        
        for pattern in patterns:
            if re.match(pattern, line):
                return True
        return False
    
    @staticmethod
    def _is_numbered_list(line: str) -> bool:
        """Detect numbered list items"""
        return bool(re.match(r'^\\d+[.)\\s]+', line))
    
    @staticmethod
    def _clean_list_item(line: str) -> str:
        """Clean list item text"""
        # Remove list markers
        cleaned = re.sub(r'^[•·▪▫◦‣⁃\\-*+]\\s*', '', line)
        cleaned = re.sub(r'^\\([a-z]\\)\\s*', '', cleaned)
        cleaned = re.sub(r'^[a-z]\\)\\s*', '', cleaned)
        return cleaned.strip()

class NCERTIngestionService:
    """Main service for NCERT PDF ingestion"""
    
    def __init__(self):
        self.pdf_processor = PDFProcessor()
        self.text_processor = TextProcessor()
    
    def validate_file(self, file: UploadFile) -> None:
        """Validate uploaded file"""
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        # Check file extension
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in SUPPORTED_FORMATS:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file format. Supported: {SUPPORTED_FORMATS}"
            )
        
        # Check file size
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        
        if file_size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400, 
                detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
            )
        
        if file_size < 1024:  # Less than 1KB
            raise HTTPException(status_code=400, detail="File appears to be empty or corrupted")
    
    def save_uploaded_file(self, file: UploadFile) -> Path:
        """Save uploaded file to disk"""
        file_id = str(uuid.uuid4())
        file_ext = Path(file.filename).suffix.lower()
        file_path = UPLOAD_DIR / f"{file_id}{file_ext}"
        
        try:
            with open(file_path, "wb") as buffer:
                content = file.file.read()
                buffer.write(content)
            
            logger.info(f"Saved file to {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"Failed to save file: {e}")
            if file_path.exists():
                file_path.unlink()
            raise HTTPException(status_code=500, detail="Failed to save uploaded file")
    
    def process_pdf(
        self, 
        file_path: Path, 
        grade: int,
        subject: str,
        lesson_title: str,
        chapter_number: Optional[int] = None,
        teacher_id: int = 1,
        preferred_engine: str = None
    ) -> Dict:
        """Process a single PDF file"""
        try:
            # Extract text
            logger.info(f"Processing PDF: {file_path}")
            raw_text, metadata = self.pdf_processor.extract_text(
                str(file_path), 
                preferred_engine=preferred_engine,
                max_pages=PREFERRED_PAGES
            )
            
            if not raw_text or len(raw_text.strip()) < 100:
                raise ValueError("Insufficient text content extracted from PDF")
            
            # Clean and limit text
            cleaned_text = self.text_processor.clean_raw_text(raw_text)
            limited_text = self.text_processor.limit_words(cleaned_text, MAX_CONTENT_WORDS)
            
            # Convert to markdown
            markdown_content = self.text_processor.convert_to_markdown(limited_text, lesson_title)
            
            # Calculate word count
            word_count = len(limited_text.split())
            
            # Extract topic tags (basic keyword extraction)
            topic_tags = self._extract_topic_tags(limited_text, subject)
            
            result = {
                'raw_text': limited_text,
                'cleaned_markdown': markdown_content,
                'word_count': word_count,
                'topic_tags': topic_tags,
                'processing_metadata': metadata,
                'extraction_status': 'completed'
            }
            
            logger.info(f"Successfully processed PDF: {word_count} words extracted")
            return result
            
        except Exception as e:
            logger.error(f"PDF processing failed: {e}")
            return {
                'raw_text': "",
                'cleaned_markdown': "",
                'word_count': 0,
                'topic_tags': [],
                'processing_metadata': {'error': str(e)},
                'extraction_status': 'failed'
            }
    
    def extract_text_from_pdf_content(
        self,
        pdf_content: bytes,
        preferred_engine: str = None,
        max_pages: int = 3
    ) -> Dict:
        """Extract text from PDF content bytes without saving to file"""
        
        # Use the PDF processor to extract text
        return self.pdf_processor.extract_text_from_pdf_content(
            pdf_content=pdf_content,
            preferred_engine=preferred_engine,
            max_pages=max_pages
        )
    
    def _extract_topic_tags(self, text: str, subject: str) -> List[str]:
        """Extract relevant topic tags from text"""
        tags = set()
        
        # Subject-specific keywords
        subject_keywords = {
            'mathematics': ['algebra', 'geometry', 'calculus', 'trigonometry', 'statistics', 'probability'],
            'science': ['physics', 'chemistry', 'biology', 'experiment', 'theory', 'law'],
            'physics': ['motion', 'force', 'energy', 'wave', 'light', 'electricity'],
            'chemistry': ['atom', 'molecule', 'reaction', 'acid', 'base', 'element'],
            'biology': ['cell', 'organism', 'evolution', 'genetics', 'ecosystem', 'photosynthesis']
        }
        
        # Get keywords for subject
        keywords = subject_keywords.get(subject.lower(), [])
        
        # Look for keywords in text
        text_lower = text.lower()
        for keyword in keywords:
            if keyword in text_lower:
                tags.add(keyword.title())
        
        # Extract chapter/section headings as tags
        headings = re.findall(r'^[A-Z][^.!?\\n]*$', text, re.MULTILINE)
        for heading in headings[:5]:  # Limit to first 5 headings
            if len(heading) < 50:
                tags.add(heading.strip())
        
        return list(tags)[:10]  # Limit to 10 tags
    
    def create_lesson_content(
        self,
        grade: int,
        subject: str,
        lesson_title: str,
        raw_text: str,
        cleaned_markdown: str,
        word_count: int,
        teacher_id: int,
        chapter_number: Optional[int] = None,
        topic_tags: Optional[List[str]] = None,
        pdf_filename: Optional[str] = None,
        page_range: Optional[str] = None,
        extraction_status: str = "completed"
    ) -> LessonContent:
        """Create lesson content record in database"""
        
        db = SessionLocal()
        try:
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
                topic_tags=topic_tags or [],
                pdf_filename=pdf_filename,
                page_range=page_range,
                extraction_status=extraction_status,
                created_at=datetime.utcnow()
            )
            
            db.add(lesson_content)
            db.commit()
            db.refresh(lesson_content)
            
            logger.info(f"Created lesson content record: {lesson_content.id}")
            return lesson_content
            
        except Exception as e:
            db.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            db.close()
    
    def get_available_engines(self) -> List[str]:
        """Get list of available PDF processing engines"""
        return self.pdf_processor.engines
    
    def cleanup_temp_file(self, file_path: Path) -> None:
        """Clean up temporary files"""
        try:
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Cleaned up temp file: {file_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup temp file {file_path}: {e}")

# Global service instance
ingestion_service = NCERTIngestionService()

def get_ingestion_service() -> NCERTIngestionService:
    """Get the global ingestion service instance"""
    return ingestion_service
