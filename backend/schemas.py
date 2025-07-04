from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel
from enum import Enum


class UserRole(str, Enum):
    student = "student"
    teacher = "teacher"

class QuestionType(str, Enum):
    numeric = "numeric"
    mcq_single = "mcq_single"  # Single correct answer
    mcq_multiple = "mcq_multiple"  # Multiple correct answers

class QuestionDifficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"

class BloomLevel(str, Enum):
    remember = "remember"
    understand = "understand" 
    apply = "apply"
    analyze = "analyze"
    evaluate = "evaluate"
    create = "create"

class AttemptStatus(str, Enum):
    in_progress = "in_progress"
    completed = "completed"
    abandoned = "abandoned"


class AssessmentCreate(BaseModel):
    topic: str
    description: str
    bloom_level: BloomLevel  # Use the enum
    num_questions: int
    pdf_content: Optional[str] = None

    class Config:
        from_attributes = True

class AssessmentResponse(BaseModel):
    id: int
    topic: str
    description: str
    bloom_level: str
    pdf_content: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class AssignmentSettingCreate(BaseModel):
    due_date: Optional[datetime] = None
    time_limit_minutes: Optional[int] = None
    max_attempts: int = 1
    retake_allowed: bool = False
    show_results_immediately: bool = True
    shuffle_questions: bool = False

    class Config:
        from_attributes = True

class AssignmentSettingResponse(AssignmentSettingCreate):
    id: int
    assessment_id: int
    created_at: datetime

class TestAttemptCreate(BaseModel):
    assessment_id: int
    student_id: int

    class Config:
        from_attributes = True

class TestAttemptResponse(BaseModel):
    id: int
    student_id: int
    assessment_id: int
    attempt_number: int
    status: AttemptStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    total_score: Optional[float] = None
    max_possible_score: Optional[float] = None
    time_spent_seconds: Optional[int] = None
    per_question_times: Optional[Dict] = None

    class Config:
        from_attributes = True

class QuestionCreate(BaseModel):
    question_text: str
    type: QuestionType
    difficulty: QuestionDifficulty
    bloom_level: BloomLevel  # Use the enum
    correct_answer: Dict
    options: Optional[Dict] = None

    class Config:
        from_attributes = True

class QuestionResponse(QuestionCreate):
    id: int
    assessment_id: int

class QuestionRegenerateRequest(BaseModel):
    topic: str
    description: str
    bloom_level: BloomLevel
    question_type: Optional[QuestionType] = None
    difficulty: Optional[QuestionDifficulty] = None

    class Config:
        from_attributes = True

class StudentResponseCreate(BaseModel):
    question_id: int
    response: str
    correct: bool
    confused: bool
    shown_at: datetime
    answered_at: datetime
    time_taken_sec: int
    time_by_type: Dict[str, int]
    time_by_difficulty: Dict[str, int]
    test_attempt_id: Optional[int] = None

    class Config:
        from_attributes = True

class StudentResponseOut(StudentResponseCreate):
    id: int
    student_id: int


class QuestionTimeCreate(BaseModel):
    question_id: int
    time_spent_seconds: int
    started_at: datetime
    completed_at: datetime

    class Config:
        from_attributes = True


class FlashcardCreate(BaseModel):
    title: str
    knowledge_content: str
    example_questions: List[Dict]  # List of 2 example questions

    class Config:
        from_attributes = True


class FlashcardResponse(FlashcardCreate):
    id: int
    assessment_id: int
    created_at: datetime


class FlashcardProgressCreate(BaseModel):
    flashcard_id: int
    knowledge_viewed: bool = False
    examples_completed: int = 0
    total_time_seconds: int = 0

    class Config:
        from_attributes = True


class FlashcardProgressResponse(FlashcardProgressCreate):
    id: int
    student_id: int
    last_accessed: datetime


class PerformanceProfileBase(BaseModel):
    total_correct: int
    total_incorrect: int
    avg_time_per_question: float
    weak_areas: Dict[str, int]
    started_at: datetime
    completed_at: datetime
    duration_seconds: int
    test_attempt_id: Optional[int] = None

    class Config:
        from_attributes = True

class PerformanceProfileResponse(PerformanceProfileBase):
    id: int
    student_id: int
    assessment_id: int

class ClassStatisticsResponse(BaseModel):
    id: int
    assessment_id: int
    total_students: int
    completed_students: int
    average_score: float
    pass_rate: float
    average_time_seconds: float
    difficulty_stats: Dict
    bloom_level_stats: Dict
    question_stats: Dict
    generated_at: datetime

    class Config:
        from_attributes = True


# Lesson Content Schemas
class LessonContentCreate(BaseModel):
    grade: int
    subject: str
    lesson_title: str
    raw_text: str
    cleaned_markdown: str
    page_range: Optional[str] = None
    chapter_number: Optional[int] = None
    topic_tags: Optional[List[str]] = None
    pdf_filename: Optional[str] = None

    class Config:
        from_attributes = True


class LessonContentResponse(BaseModel):
    id: str
    grade: int
    subject: str
    lesson_title: str
    raw_text: str
    cleaned_markdown: str
    page_range: Optional[str] = None
    word_count: int
    created_at: datetime
    uploaded_by: int
    chapter_number: Optional[int] = None
    topic_tags: Optional[List[str]] = None
    pdf_filename: Optional[str] = None
    extraction_status: str
    
    # AI-Enhanced Content Fields
    enhanced_content: Optional[Dict] = None
    learning_objectives: Optional[List[str]] = None
    key_concepts: Optional[List[Dict]] = None
    practice_questions: Optional[List[Dict]] = None
    difficulty_level: Optional[str] = None
    estimated_time: Optional[int] = None
    ai_enhancement_status: Optional[str] = "pending"

    class Config:
        from_attributes = True


class LessonContentUpdate(BaseModel):
    lesson_title: Optional[str] = None
    cleaned_markdown: Optional[str] = None
    chapter_number: Optional[int] = None
    topic_tags: Optional[List[str]] = None
    extraction_status: Optional[str] = None

    class Config:
        from_attributes = True


class PDFUploadRequest(BaseModel):
    grade: int
    subject: str
    lesson_title: str
    chapter_number: Optional[int] = None

    class Config:
        from_attributes = True


class LessonContentFilter(BaseModel):
    grade: Optional[int] = None
    subject: Optional[str] = None
    chapter_number: Optional[int] = None
    search_query: Optional[str] = None

    class Config:
        from_attributes = True


# Educational Content Schemas
class EducationalContentCreate(BaseModel):
    lesson_content_id: str
    pdf_text_excerpt: Optional[str] = None
    human_additional_text: Optional[str] = None
    content_title: str
    grade: int
    subject: str
    bloom_level: str = "understand"

    class Config:
        from_attributes = True


class EducationalContentResponse(BaseModel):
    id: str
    lesson_content_id: str
    teacher_id: int
    pdf_text_excerpt: Optional[str] = None
    human_additional_text: Optional[str] = None
    content_data: Optional[Dict] = None
    content_title: str
    content_summary: Optional[str] = None
    grade: int
    subject: str
    bloom_level: str
    generation_status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ContentGenerationRequest(BaseModel):
    lesson_content_id: str
    selected_text_excerpt: Optional[str] = None
    additional_instructions: Optional[str] = None
    content_title: str
    bloom_level: str = "understand"

    class Config:
        from_attributes = True


class TextExcerptSelection(BaseModel):
    start_position: int
    end_position: int
    selected_text: str

    class Config:
        from_attributes = True
