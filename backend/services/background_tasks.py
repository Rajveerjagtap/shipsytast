"""
Background Task System for PDF Processing
Uses Celery with Redis backend for asynchronous PDF processing
"""
import os
import logging
from typing import Dict, Optional, List
from datetime import datetime
from pathlib import Path

# Celery imports (with fallback for when not available)
try:
    from celery import Celery
    from celery.result import AsyncResult
    CELERY_AVAILABLE = True
except ImportError:
    CELERY_AVAILABLE = False

from sqlalchemy.orm import Session
from database import SessionLocal
from models import LessonContent
from services.pdf_ingestion import NCERTIngestionService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Redis configuration
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', REDIS_URL)
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', REDIS_URL)

# Initialize Celery app
if CELERY_AVAILABLE:
    celery_app = Celery(
        'pdf_processor',
        broker=CELERY_BROKER_URL,
        backend=CELERY_RESULT_BACKEND,
        include=['services.background_tasks']
    )
    
    # Celery configuration
    celery_app.conf.update(
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='UTC',
        enable_utc=True,
        task_track_started=True,
        task_time_limit=30 * 60,  # 30 minutes
        task_soft_time_limit=25 * 60,  # 25 minutes
        worker_prefetch_multiplier=1,
        worker_max_tasks_per_child=50,
    )
else:
    celery_app = None
    logger.warning("Celery not available. Background processing disabled.")

class TaskStatus:
    """Task status constants"""
    PENDING = 'PENDING'
    STARTED = 'STARTED'
    SUCCESS = 'SUCCESS'
    FAILURE = 'FAILURE'
    RETRY = 'RETRY'
    REVOKED = 'REVOKED'

class BackgroundTaskManager:
    """Manager for background PDF processing tasks"""
    
    def __init__(self):
        self.ingestion_service = NCERTIngestionService()
    
    def submit_pdf_processing_task(
        self,
        file_path: str,
        grade: int,
        subject: str,
        lesson_title: str,
        teacher_id: int,
        chapter_number: Optional[int] = None,
        pdf_filename: Optional[str] = None,
        preferred_engine: Optional[str] = None
    ) -> Dict:
        """Submit a PDF processing task"""
        
        if not CELERY_AVAILABLE:
            # Fallback: process synchronously
            logger.warning("Celery not available. Processing PDF synchronously.")
            return self._process_pdf_sync(
                file_path, grade, subject, lesson_title, teacher_id,
                chapter_number, pdf_filename, preferred_engine
            )
        
        try:
            # Submit async task
            task = process_pdf_task.delay(
                file_path=file_path,
                grade=grade,
                subject=subject,
                lesson_title=lesson_title,
                teacher_id=teacher_id,
                chapter_number=chapter_number,
                pdf_filename=pdf_filename,
                preferred_engine=preferred_engine
            )
            
            logger.info(f"Submitted PDF processing task: {task.id}")
            
            return {
                'task_id': task.id,
                'status': TaskStatus.PENDING,
                'message': 'PDF processing task submitted successfully'
            }
            
        except Exception as e:
            logger.error(f"Failed to submit task: {e}")
            return {
                'task_id': None,
                'status': TaskStatus.FAILURE,
                'message': f'Failed to submit task: {str(e)}'
            }
    
    def get_task_status(self, task_id: str) -> Dict:
        """Get status of a background task"""
        
        if not CELERY_AVAILABLE or not task_id:
            return {
                'task_id': task_id,
                'status': TaskStatus.FAILURE,
                'message': 'Task tracking not available'
            }
        
        try:
            result = AsyncResult(task_id, app=celery_app)
            
            response = {
                'task_id': task_id,
                'status': result.status,
                'message': ''
            }
            
            if result.status == TaskStatus.PENDING:
                response['message'] = 'Task is waiting to be processed'
            
            elif result.status == TaskStatus.STARTED:
                response['message'] = 'Task processing has started'
                if result.info:
                    response.update(result.info)
            
            elif result.status == TaskStatus.SUCCESS:
                response['message'] = 'Task completed successfully'
                response['result'] = result.result
            
            elif result.status == TaskStatus.FAILURE:
                response['message'] = f'Task failed: {str(result.info)}'
                response['error'] = str(result.info)
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to get task status: {e}")
            return {
                'task_id': task_id,
                'status': TaskStatus.FAILURE,
                'message': f'Failed to get task status: {str(e)}'
            }
    
    def cancel_task(self, task_id: str) -> Dict:
        """Cancel a background task"""
        
        if not CELERY_AVAILABLE or not task_id:
            return {
                'task_id': task_id,
                'status': TaskStatus.FAILURE,
                'message': 'Task cancellation not available'
            }
        
        try:
            celery_app.control.revoke(task_id, terminate=True)
            
            return {
                'task_id': task_id,
                'status': TaskStatus.REVOKED,
                'message': 'Task cancelled successfully'
            }
            
        except Exception as e:
            logger.error(f"Failed to cancel task: {e}")
            return {
                'task_id': task_id,
                'status': TaskStatus.FAILURE,
                'message': f'Failed to cancel task: {str(e)}'
            }
    
    def _process_pdf_sync(
        self,
        file_path: str,
        grade: int,
        subject: str,
        lesson_title: str,
        teacher_id: int,
        chapter_number: Optional[int] = None,
        pdf_filename: Optional[str] = None,
        preferred_engine: Optional[str] = None
    ) -> Dict:
        """Process PDF synchronously (fallback when Celery not available)"""
        
        try:
            file_path_obj = Path(file_path)
            
            # Process the PDF
            result = self.ingestion_service.process_pdf(
                file_path_obj, grade, subject, lesson_title,
                chapter_number, teacher_id, preferred_engine
            )
            
            # Create lesson content record
            lesson_content = self.ingestion_service.create_lesson_content(
                grade=grade,
                subject=subject,
                lesson_title=lesson_title,
                raw_text=result['raw_text'],
                cleaned_markdown=result['cleaned_markdown'],
                word_count=result['word_count'],
                teacher_id=teacher_id,
                chapter_number=chapter_number,
                topic_tags=result['topic_tags'],
                pdf_filename=pdf_filename,
                extraction_status=result['extraction_status']
            )
            
            # Cleanup
            self.ingestion_service.cleanup_temp_file(file_path_obj)
            
            return {
                'task_id': 'sync_processing',
                'status': TaskStatus.SUCCESS,
                'message': 'PDF processed successfully',
                'result': {
                    'lesson_content_id': lesson_content.id,
                    'word_count': lesson_content.word_count,
                    'extraction_status': lesson_content.extraction_status
                }
            }
            
        except Exception as e:
            logger.error(f"Synchronous PDF processing failed: {e}")
            
            # Cleanup on error
            try:
                self.ingestion_service.cleanup_temp_file(Path(file_path))
            except:
                pass
            
            return {
                'task_id': 'sync_processing',
                'status': TaskStatus.FAILURE,
                'message': f'PDF processing failed: {str(e)}'
            }
    
    def get_processing_status(self) -> Dict:
        """Get overall processing status and statistics"""
        
        try:
            # Get basic system status
            status_info = {
                'celery_available': CELERY_AVAILABLE,
                'timestamp': datetime.utcnow().isoformat(),
                'system_status': 'operational'
            }
            
            if CELERY_AVAILABLE:
                # Get active tasks
                active_tasks = get_active_tasks()
                status_info['active_tasks'] = len(active_tasks)
                status_info['active_task_details'] = active_tasks
                
                # Get worker stats
                worker_stats = get_worker_stats()
                status_info['worker_stats'] = worker_stats
                
                # Get queue information
                try:
                    inspect = celery_app.control.inspect()
                    reserved = inspect.reserved()
                    scheduled = inspect.scheduled()
                    
                    status_info['queued_tasks'] = 0
                    status_info['scheduled_tasks'] = 0
                    
                    if reserved:
                        for worker, tasks in reserved.items():
                            status_info['queued_tasks'] += len(tasks)
                    
                    if scheduled:
                        for worker, tasks in scheduled.items():
                            status_info['scheduled_tasks'] += len(tasks)
                
                except Exception as e:
                    logger.warning(f"Could not get queue information: {e}")
                    status_info['queue_info_error'] = str(e)
            
            else:
                status_info['message'] = 'Background processing disabled - Celery not available'
                status_info['active_tasks'] = 0
                status_info['processing_mode'] = 'synchronous_only'
            
            # Get database statistics
            try:
                db = SessionLocal()
                total_lessons = db.query(LessonContent).count()
                completed_lessons = db.query(LessonContent).filter(
                    LessonContent.extraction_status == 'completed'
                ).count()
                failed_lessons = db.query(LessonContent).filter(
                    LessonContent.extraction_status == 'failed'
                ).count()
                
                status_info['database_stats'] = {
                    'total_lessons': total_lessons,
                    'completed_lessons': completed_lessons,
                    'failed_lessons': failed_lessons,
                    'success_rate': (completed_lessons / total_lessons * 100) if total_lessons > 0 else 0
                }
                
                db.close()
                
            except Exception as e:
                logger.warning(f"Could not get database stats: {e}")
                status_info['database_stats_error'] = str(e)
            
            return status_info
            
        except Exception as e:
            logger.error(f"Failed to get processing status: {e}")
            return {
                'system_status': 'error',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }

# Celery tasks (only defined if Celery is available)
if CELERY_AVAILABLE:
    
    @celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
    def process_pdf_task(
        self,
        file_path: str,
        grade: int,
        subject: str,
        lesson_title: str,
        teacher_id: int,
        chapter_number: Optional[int] = None,
        pdf_filename: Optional[str] = None,
        preferred_engine: Optional[str] = None
    ):
        """
        Celery task for processing PDF files
        """
        try:
            # Update task status
            self.update_state(
                state=TaskStatus.STARTED,
                meta={'message': 'Starting PDF processing', 'progress': 0}
            )
            
            logger.info(f"Processing PDF task {self.request.id}: {file_path}")
            
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                raise FileNotFoundError(f"PDF file not found: {file_path}")
            
            # Initialize service
            ingestion_service = NCERTIngestionService()
            
            # Update progress
            self.update_state(
                state=TaskStatus.STARTED,
                meta={'message': 'Extracting text from PDF', 'progress': 25}
            )
            
            # Process the PDF
            result = ingestion_service.process_pdf(
                file_path_obj, grade, subject, lesson_title,
                chapter_number, teacher_id, preferred_engine
            )
            
            if result['extraction_status'] == 'failed':
                raise ValueError(f"PDF extraction failed: {result.get('processing_metadata', {}).get('error', 'Unknown error')}")
            
            # Update progress
            self.update_state(
                state=TaskStatus.STARTED,
                meta={'message': 'Saving to database', 'progress': 75}
            )
            
            # Create lesson content record
            lesson_content = ingestion_service.create_lesson_content(
                grade=grade,
                subject=subject,
                lesson_title=lesson_title,
                raw_text=result['raw_text'],
                cleaned_markdown=result['cleaned_markdown'],
                word_count=result['word_count'],
                teacher_id=teacher_id,
                chapter_number=chapter_number,
                topic_tags=result['topic_tags'],
                pdf_filename=pdf_filename,
                extraction_status=result['extraction_status']
            )
            
            # Update progress
            self.update_state(
                state=TaskStatus.STARTED,
                meta={'message': 'Cleaning up files', 'progress': 90}
            )
            
            # Cleanup temp file
            ingestion_service.cleanup_temp_file(file_path_obj)
            
            # Return success result
            return {
                'lesson_content_id': lesson_content.id,
                'word_count': lesson_content.word_count,
                'extraction_status': lesson_content.extraction_status,
                'topic_tags': lesson_content.topic_tags,
                'processing_metadata': result['processing_metadata']
            }
            
        except Exception as exc:
            logger.error(f"PDF processing task failed: {exc}")
            
            # Cleanup on error
            try:
                ingestion_service = NCERTIngestionService()
                ingestion_service.cleanup_temp_file(Path(file_path))
            except:
                pass
            
            # Retry logic
            if self.request.retries < self.max_retries:
                logger.info(f"Retrying task {self.request.id} (attempt {self.request.retries + 1})")
                raise self.retry(exc=exc)
            
            # Final failure
            raise exc
    
    @celery_app.task
    def bulk_process_pdfs_task(pdf_files: List[Dict]) -> Dict:
        """
        Celery task for bulk processing multiple PDF files
        """
        results = []
        failed_files = []
        
        for pdf_info in pdf_files:
            try:
                result = process_pdf_task.delay(**pdf_info)
                results.append({
                    'file': pdf_info.get('pdf_filename', 'unknown'),
                    'task_id': result.id,
                    'status': 'submitted'
                })
            except Exception as e:
                failed_files.append({
                    'file': pdf_info.get('pdf_filename', 'unknown'),
                    'error': str(e)
                })
        
        return {
            'submitted_tasks': len(results),
            'failed_submissions': len(failed_files),
            'results': results,
            'failures': failed_files
        }

else:
    # Dummy functions when Celery is not available
    def process_pdf_task(*args, **kwargs):
        raise RuntimeError("Celery not available for background processing")
    
    def bulk_process_pdfs_task(*args, **kwargs):
        raise RuntimeError("Celery not available for background processing")

# Global task manager instance
task_manager = BackgroundTaskManager()

def get_task_manager() -> BackgroundTaskManager:
    """Get the global task manager instance"""
    return task_manager

# Utility functions for monitoring
def get_active_tasks() -> List[Dict]:
    """Get list of active tasks"""
    if not CELERY_AVAILABLE:
        return []
    
    try:
        inspect = celery_app.control.inspect()
        active_tasks = inspect.active()
        
        if not active_tasks:
            return []
        
        tasks = []
        for worker, task_list in active_tasks.items():
            for task in task_list:
                tasks.append({
                    'task_id': task['id'],
                    'name': task['name'],
                    'worker': worker,
                    'args': task.get('args', []),
                    'kwargs': task.get('kwargs', {}),
                    'started': task.get('time_start', 0)
                })
        
        return tasks
        
    except Exception as e:
        logger.error(f"Failed to get active tasks: {e}")
        return []

def get_worker_stats() -> Dict:
    """Get worker statistics"""
    if not CELERY_AVAILABLE:
        return {'error': 'Celery not available'}
    
    try:
        inspect = celery_app.control.inspect()
        stats = inspect.stats()
        return stats or {}
        
    except Exception as e:
        logger.error(f"Failed to get worker stats: {e}")
        return {'error': str(e)}
