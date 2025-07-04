// API configuration
export const API_BASE_URL = 'http://localhost:8000';//'http://localhost:8080'is for Malayaj's System change to 8000 for yours 

export const API_ENDPOINTS = {
    assessments: `${API_BASE_URL}/assessments`,
    createAssessment: `${API_BASE_URL}/assessment`,
    getAssessment: (id: number) => `${API_BASE_URL}/assessment/${id}`,
    getAssessmentWithAnswers: (id: number) => `${API_BASE_URL}/assessment/${id}/teacher-view`,
    deleteAssessment: (id: number) => `${API_BASE_URL}/assessment/${id}`,
    submitResponse: (assessmentId: number) => `${API_BASE_URL}/assessment/${assessmentId}/submit-response`,
    completeAssessment: (assessmentId: number) => `${API_BASE_URL}/assessment/${assessmentId}/complete`,
    selectUserType: `${API_BASE_URL}/select-user-type`,
    studentStats: (studentId: number) => `${API_BASE_URL}/student/${studentId}/statistics`,
    studentPerformanceReport: (studentId: number) => `${API_BASE_URL}/student/${studentId}/performance-report`,
    createStudyContent: `${API_BASE_URL}/study-content`,
    getStudyContent: (topic: string) => `${API_BASE_URL}/study-content/${encodeURIComponent(topic)}`,

    // Assignment Settings
    assignmentSettings: (assessmentId: number) => `${API_BASE_URL}/assessment/${assessmentId}/assignment-settings`,

    // Test Attempts
    startAttempt: (assessmentId: number) => `${API_BASE_URL}/assessment/${assessmentId}/start-attempt`,
    getStudentAttempts: (studentId: number, assessmentId: number) => `${API_BASE_URL}/student/${studentId}/attempts/${assessmentId}`,
    getStudentAssessmentPerformance: (studentId: number, assessmentId: number) => `${API_BASE_URL}/student/${studentId}/assessment/${assessmentId}/performance`,
    completeAttempt: (assessmentId: number) => `${API_BASE_URL}/assessment/${assessmentId}/complete-attempt`,

    // Question Management
    regenerateQuestion: (questionId: number) => `${API_BASE_URL}/question/${questionId}/regenerate`,

    // Statistics
    assessmentStatistics: (assessmentId: number) => `${API_BASE_URL}/assessment/${assessmentId}/statistics`,
    assessmentAnalytics: (assessmentId: number) => `${API_BASE_URL}/assessment/${assessmentId}/analytics-visualization`,
    classStatistics: `${API_BASE_URL}/class-statistics`,

    // Flashcards and Study First
    createFlashcards: (assessmentId: number) => `${API_BASE_URL}/assessment/${assessmentId}/flashcards`,
    getFlashcards: (assessmentId: number) => `${API_BASE_URL}/assessment/${assessmentId}/flashcards`,
    updateFlashcardProgress: (flashcardId: number) => `${API_BASE_URL}/flashcard/${flashcardId}/progress`,

    // Per-question time tracking
    recordQuestionTime: (attemptId: number) => `${API_BASE_URL}/attempt/${attemptId}/question-time`,

    // Lesson Content Management
    uploadLessonContent: `${API_BASE_URL}/lesson-content/upload`,
    getLessonContent: `${API_BASE_URL}/lesson-content`,
    deleteLessonContent: (id: string) => `${API_BASE_URL}/lesson-content/${id}`,
    getLessonById: (id: string) => `${API_BASE_URL}/lesson-content/${id}`,

    // Educational Content Generation
    generateEducationalContent: `${API_BASE_URL}/educational-content/generate`,
    getEducationalContent: (contentId: string) => `${API_BASE_URL}/educational-content/${contentId}`,
    getEducationalContentByLesson: (lessonId: string) => `${API_BASE_URL}/educational-content/lesson/${lessonId}`,
    getContentGenerationStatus: (contentId: string) => `${API_BASE_URL}/educational-content/${contentId}/status`,

    // Text Excerpt Selection
    extractTextExcerpt: (lessonId: string) => `${API_BASE_URL}/lesson-content/${lessonId}/excerpt`,

    // Authentication
    logout: `${API_BASE_URL}/logout`,
    authStatus: `${API_BASE_URL}/auth/status`,
    clearSession: `${API_BASE_URL}/auth/clear-session`,
};

// Types for API requests/responses
export interface AssessmentCreate {
    topic: string;
    description: string;
    bloom_level: BloomLevel;
    num_questions: number;
    pdf_content?: string;
}

export interface AssignmentSettings {
    due_date?: string;
    time_limit_minutes?: number;
    max_attempts: number;
    retake_allowed: boolean;
    show_results_immediately: boolean;
    shuffle_questions: boolean;
}

export interface TestAttempt {
    id: number;
    student_id: number;
    assessment_id: number;
    attempt_number: number;
    status: 'in_progress' | 'completed' | 'abandoned';
    started_at: string;
    completed_at?: string;
    total_score?: number;
    max_possible_score?: number;
    time_spent_seconds?: number;
}

export interface StudentResponse {
    question_id: number;
    response: string;
    correct: boolean;
    confused: boolean;
    shown_at: string;
    answered_at: string;
    time_taken_sec: number;
    time_by_type: Record<string, number>;
    time_by_difficulty: Record<string, number>;
    test_attempt_id?: number;
}

export interface QuestionRegenerateRequest {
    topic: string;
    description: string;
    bloom_level: BloomLevel;
    question_type?: 'mcq_single' | 'mcq_multiple' | 'numeric';
    difficulty?: 'easy' | 'medium' | 'hard';
}

export interface StudentAssessmentPerformance {
    student_id: number;
    assessment_id: number;
    assessment_topic: string;
    performance_summary: {
        total_attempts: number;
        completed_attempts: number;
        in_progress_attempts: number;
        best_score: number;
        average_score: number;
        latest_score: number;
        improvement_trend: 'improving' | 'declining' | 'stable';
        total_time_spent_seconds: number;
        weak_areas: Record<string, number>;
    };
    attempt_control: {
        max_attempts: number;
        remaining_attempts: number;
        can_attempt: boolean;
        due_date_passed: boolean;
        retake_allowed: boolean;
    };
    attempt_history: TestAttempt[];
    assignment_settings?: AssignmentSettings;
}

export interface AttemptCompletionResponse {
    message: string;
    attempt_id: number;
    final_score: number;
    max_possible_score: number;
    percentage: number;
    time_spent_seconds: number;
}

export interface Flashcard {
    id: number;
    title: string;
    knowledge_content: string;
    example_questions: ExampleQuestion[];
    created_at: string;
}

export interface ExampleQuestion {
    question: string;
    type: 'mcq_single' | 'mcq_multiple' | 'numeric';
    options?: Record<string, string>;
    correct_answer: {
        answer?: string;
        answers?: string[];
        value?: number;
        tolerance?: number;
    };
    explanation: string;
}

export interface FlashcardProgress {
    flashcard_id: number;
    knowledge_viewed: boolean;
    examples_completed: number;
    total_time_seconds: number;
    last_accessed: string;
}

export interface QuestionTime {
    question_id: number;
    time_spent_seconds: number;
    started_at: string;
    completed_at: string;
}

export interface LessonContent {
    id: string;
    grade: number;
    subject: string;
    lesson_title: string;
    raw_text: string;
    cleaned_markdown: string;
    page_range?: string;
    word_count: number;
    created_at: string;
    uploaded_by: number;
    chapter_number?: number;
    topic_tags?: string[];
    pdf_filename?: string;
    extraction_status: string;
}

export interface LessonContentUpload {
    grade: number;
    subject: string;
    lesson_title: string;
    chapter_number?: number;
    teacher_id: number;
}

export type BloomLevel = 'remember' | 'understand' | 'apply' | 'analyze' | 'evaluate' | 'create';
export type QuestionType = 'mcq_single' | 'mcq_multiple' | 'numeric';
export type QuestionDifficulty = 'easy' | 'medium' | 'hard';
