import React, { useState, useEffect } from 'react';
import { ChevronDown, BookOpen, Eye, CheckSquare, Square } from 'lucide-react';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import Input from '../../components/ui/Input';
import Select from '../../components/ui/Select';
import Modal from '../../components/ui/Modal';
import { API_BASE_URL } from '../../config/api';

interface LessonContent {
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
    // AI-Enhanced Content Fields
    enhanced_content?: any;
    learning_objectives?: string[];
    key_concepts?: Array<{ term: string; definition: string }>;
    practice_questions?: Array<{ type: string; question: string; options?: string[]; correct_answer?: string }>;
    difficulty_level?: string;
    estimated_time?: number;
    ai_enhancement_status?: string;
}

interface LessonContentSelectorProps {
    onContentSelected?: (content: string, useAutoContent: boolean) => void;
    selectedGrade?: number;
    selectedSubject?: string;
}

const LessonContentSelector: React.FC<LessonContentSelectorProps> = ({
    onContentSelected,
    selectedGrade,
    selectedSubject
}) => {
    const [grade, setGrade] = useState<number>(selectedGrade || 10);
    const [subject, setSubject] = useState<string>(selectedSubject || '');
    const [availableSubjects, setAvailableSubjects] = useState<string[]>([]);
    const [availableLessons, setAvailableLessons] = useState<LessonContent[]>([]);
    const [selectedLessonId, setSelectedLessonId] = useState<string>('');
    const [selectedLesson, setSelectedLesson] = useState<LessonContent | null>(null);
    const [useAutoContent, setUseAutoContent] = useState(false);
    const [manualContent, setManualContent] = useState('');
    const [showPreview, setShowPreview] = useState(false);
    const [loading, setLoading] = useState(false);

    // Grade options
    const gradeOptions = Array.from({ length: 12 }, (_, i) => ({
        value: i + 1,
        label: `Class ${i + 1}`
    }));

    // Fetch available subjects when grade changes
    useEffect(() => {
        const fetchSubjects = async () => {
            try {
                setLoading(true);
                const response = await fetch(
                    `${API_BASE_URL}/lesson-content?teacher_id=1&grade=${grade}&limit=100`
                );

                if (response.ok) {
                    const lessons = await response.json();
                    const uniqueSubjects = Array.from(new Set(
                        lessons.map((lesson: LessonContent) => lesson.subject)
                    ));
                    setAvailableSubjects(uniqueSubjects as string[]);

                    // Reset subject if it's not available for this grade
                    if (subject && !uniqueSubjects.includes(subject)) {
                        setSubject('');
                        setAvailableLessons([]);
                        setSelectedLessonId('');
                        setSelectedLesson(null);
                    }
                }
            } catch (error) {
                console.error('Error fetching subjects:', error);
            } finally {
                setLoading(false);
            }
        };

        fetchSubjects();
    }, [grade]);

    // Fetch available lessons when grade or subject changes
    useEffect(() => {
        const fetchLessons = async () => {
            if (!subject) {
                setAvailableLessons([]);
                return;
            }

            try {
                setLoading(true);
                const response = await fetch(
                    `${API_BASE_URL}/lesson-content?teacher_id=1&grade=${grade}&subject=${encodeURIComponent(subject)}&limit=100`
                );

                if (response.ok) {
                    const lessons = await response.json();
                    setAvailableLessons(lessons);

                    // Reset lesson selection if current lesson is not available
                    if (selectedLessonId && !lessons.find((l: LessonContent) => l.id === selectedLessonId)) {
                        setSelectedLessonId('');
                        setSelectedLesson(null);
                    }
                }
            } catch (error) {
                console.error('Error fetching lessons:', error);
            } finally {
                setLoading(false);
            }
        };

        fetchLessons();
    }, [grade, subject]);

    // Handle lesson selection
    const handleLessonChange = (lessonId: string) => {
        setSelectedLessonId(lessonId);
        const lesson = availableLessons.find(l => l.id === lessonId);
        setSelectedLesson(lesson || null);

        if (lesson && useAutoContent) {
            // Use enhanced content if available, otherwise fall back to cleaned markdown
            const contentToUse = lesson.ai_enhancement_status === 'completed' && lesson.enhanced_content?.enhanced_markdown
                ? lesson.enhanced_content.enhanced_markdown
                : lesson.cleaned_markdown;
            onContentSelected?.(contentToUse, true);
        }
    };

    // Handle auto content toggle
    const handleAutoContentToggle = () => {
        const newUseAutoContent = !useAutoContent;
        setUseAutoContent(newUseAutoContent);

        if (newUseAutoContent && selectedLesson) {
            // Use enhanced content if available, otherwise fall back to cleaned markdown
            const contentToUse = selectedLesson.ai_enhancement_status === 'completed' && selectedLesson.enhanced_content?.enhanced_markdown
                ? selectedLesson.enhanced_content.enhanced_markdown
                : selectedLesson.cleaned_markdown;
            onContentSelected?.(contentToUse, true);
        } else {
            // Switch to manual content
            onContentSelected?.(manualContent, false);
        }
    };

    // Handle manual content change
    const handleManualContentChange = (content: string) => {
        setManualContent(content);
        if (!useAutoContent) {
            onContentSelected?.(content, false);
        }
    };

    // Truncate text for preview
    const truncateText = (text: string, maxLength: number = 1500) => {
        if (text.length <= maxLength) return text;
        return text.substring(0, maxLength) + '...';
    };

    return (
        <>
            <Card className="p-6">
                <div className="flex items-center gap-3 mb-6">
                    <BookOpen className="w-6 h-6 text-primary-600" />
                    <h3 className="text-xl font-semibold text-gray-900">
                        Lesson Content Integration
                    </h3>
                </div>

                <div className="space-y-6">
                    {/* Grade and Subject Selection */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Select Grade
                            </label>
                            <Select
                                value={grade}
                                onChange={(value) => setGrade(Number(value))}
                                options={gradeOptions}
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Select Subject
                            </label>
                            <Select
                                value={subject}
                                onChange={setSubject}
                                options={availableSubjects.map(subj => ({
                                    value: subj,
                                    label: subj
                                }))}
                                placeholder="Choose a subject..."
                                disabled={availableSubjects.length === 0}
                            />
                        </div>
                    </div>

                    {/* Lesson Selection */}
                    {availableLessons.length > 0 && (
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Select Lesson
                            </label>
                            <Select
                                value={selectedLessonId}
                                onChange={handleLessonChange}
                                options={availableLessons.map(lesson => ({
                                    value: lesson.id,
                                    label: `${lesson.chapter_number ? `Ch ${lesson.chapter_number}: ` : ''}${lesson.lesson_title}`
                                }))}
                                placeholder="Choose a lesson..."
                            />
                        </div>
                    )}

                    {/* Selected Lesson Info */}
                    {selectedLesson && (
                        <div className="bg-gray-50 rounded-lg p-4">
                            <div className="flex items-center justify-between mb-3">
                                <div>
                                    <h4 className="font-medium text-gray-900">{selectedLesson.lesson_title}</h4>
                                    <p className="text-sm text-gray-600">
                                        Grade {selectedLesson.grade} • {selectedLesson.subject}
                                        {selectedLesson.chapter_number && ` • Chapter ${selectedLesson.chapter_number}`}
                                    </p>
                                    <div className="flex items-center gap-4 text-sm text-gray-500">
                                        <span>{selectedLesson.word_count} words</span>
                                        <span>Status: {selectedLesson.extraction_status}</span>
                                        {selectedLesson.ai_enhancement_status && (
                                            <span className={`px-2 py-1 rounded-full text-xs ${selectedLesson.ai_enhancement_status === 'completed'
                                                    ? 'bg-green-100 text-green-700'
                                                    : selectedLesson.ai_enhancement_status === 'processing'
                                                        ? 'bg-yellow-100 text-yellow-700'
                                                        : selectedLesson.ai_enhancement_status === 'failed'
                                                            ? 'bg-red-100 text-red-700'
                                                            : 'bg-gray-100 text-gray-700'
                                                }`}>
                                                AI: {selectedLesson.ai_enhancement_status}
                                            </span>
                                        )}
                                    </div>
                                    {selectedLesson.difficulty_level && selectedLesson.estimated_time && (
                                        <p className="text-sm text-gray-500">
                                            Difficulty: {selectedLesson.difficulty_level} • Est. time: {selectedLesson.estimated_time} min
                                        </p>
                                    )}
                                </div>
                                <Button
                                    variant="outline"
                                    size="sm"
                                    onClick={() => setShowPreview(true)}
                                    icon={Eye}
                                >
                                    Preview
                                </Button>
                            </div>

                            {/* Auto Content Toggle */}
                            <div className="flex items-center gap-3 mb-4">
                                <button
                                    onClick={handleAutoContentToggle}
                                    className="flex items-center gap-2 text-sm"
                                >
                                    {useAutoContent ? (
                                        <CheckSquare className="w-4 h-4 text-primary-600" />
                                    ) : (
                                        <Square className="w-4 h-4 text-gray-400" />
                                    )}
                                    <span className="text-gray-700">
                                        Use this auto-generated content
                                    </span>
                                </button>
                            </div>

                            {/* Content Area */}
                            <div>
                                {useAutoContent ? (
                                    <div className="bg-white rounded border p-4">
                                        <div className="flex items-center justify-between mb-2">
                                            <label className="text-sm font-medium text-gray-700">
                                                {selectedLesson.ai_enhancement_status === 'completed' ? 'AI-Enhanced Content (Read-only)' : 'Auto-Generated Content (Read-only)'}
                                            </label>
                                            <span className="text-xs text-gray-500">
                                                {selectedLesson.word_count} words
                                            </span>
                                        </div>

                                        {/* Show enhanced content if available */}
                                        {selectedLesson.ai_enhancement_status === 'completed' && selectedLesson.enhanced_content?.enhanced_markdown ? (
                                            <div className="space-y-4">
                                                {/* Enhanced content preview */}
                                                <div className="prose prose-sm max-w-none bg-gray-50 rounded p-3 max-h-40 overflow-y-auto">
                                                    <div className="whitespace-pre-wrap text-sm text-gray-700">
                                                        {truncateText(selectedLesson.enhanced_content.enhanced_markdown, 500)}
                                                    </div>
                                                    {selectedLesson.enhanced_content.enhanced_markdown.length > 500 && (
                                                        <button
                                                            onClick={() => setShowPreview(true)}
                                                            className="text-primary-600 text-sm hover:underline mt-2"
                                                        >
                                                            View full enhanced content...
                                                        </button>
                                                    )}
                                                </div>

                                                {/* Quick overview of enhanced features */}
                                                <div className="grid grid-cols-2 gap-2 text-xs">
                                                    {selectedLesson.learning_objectives && (
                                                        <div className="bg-blue-50 text-blue-700 p-2 rounded">
                                                            📚 {selectedLesson.learning_objectives.length} Learning Objectives
                                                        </div>
                                                    )}
                                                    {selectedLesson.key_concepts && (
                                                        <div className="bg-green-50 text-green-700 p-2 rounded">
                                                            🔑 {selectedLesson.key_concepts.length} Key Concepts
                                                        </div>
                                                    )}
                                                    {selectedLesson.practice_questions && (
                                                        <div className="bg-purple-50 text-purple-700 p-2 rounded">
                                                            ❓ {selectedLesson.practice_questions.length} Practice Questions
                                                        </div>
                                                    )}
                                                    {selectedLesson.enhanced_content?.examples && (
                                                        <div className="bg-yellow-50 text-yellow-700 p-2 rounded">
                                                            💡 {selectedLesson.enhanced_content.examples.length} Examples
                                                        </div>
                                                    )}
                                                </div>
                                            </div>
                                        ) : (
                                            /* Show basic cleaned markdown if no enhanced content */
                                            <div className="prose prose-sm max-w-none bg-gray-50 rounded p-3 max-h-40 overflow-y-auto">
                                                <div className="whitespace-pre-wrap text-sm text-gray-700">
                                                    {truncateText(selectedLesson.cleaned_markdown, 500)}
                                                </div>
                                                {selectedLesson.cleaned_markdown.length > 500 && (
                                                    <button
                                                        onClick={() => setShowPreview(true)}
                                                        className="text-primary-600 text-sm hover:underline mt-2"
                                                    >
                                                        View full content...
                                                    </button>
                                                )}
                                            </div>
                                        )}
                                    </div>
                                ) : (
                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 mb-2">
                                            Write Your Own Content
                                        </label>
                                        <textarea
                                            value={manualContent}
                                            onChange={(e) => handleManualContentChange(e.target.value)}
                                            placeholder="Enter your lesson content here..."
                                            className="w-full h-40 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-vertical"
                                        />
                                        <p className="text-sm text-gray-500 mt-1">
                                            {manualContent.split(' ').filter(word => word.length > 0).length} words
                                        </p>
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {/* No lessons available message */}
                    {subject && availableLessons.length === 0 && !loading && (
                        <div className="text-center py-8 text-gray-500">
                            <BookOpen className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                            <p>No lesson content available for {subject} - Grade {grade}</p>
                            <p className="text-sm">Upload some lesson content first to use this feature.</p>
                        </div>
                    )}

                    {/* Loading state */}
                    {loading && (
                        <div className="text-center py-4">
                            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto"></div>
                            <p className="text-sm text-gray-500 mt-2">Loading...</p>
                        </div>
                    )}
                </div>
            </Card>

            {/* Preview Modal */}
            <Modal
                isOpen={showPreview}
                onClose={() => setShowPreview(false)}
                title={selectedLesson?.lesson_title || 'Lesson Preview'}
                size="lg"
            >
                {selectedLesson && (
                    <div className="space-y-4">
                        <div className="flex items-center justify-between py-2 border-b">
                            <div>
                                <h4 className="font-medium">{selectedLesson.lesson_title}</h4>
                                <p className="text-sm text-gray-600">
                                    Grade {selectedLesson.grade} • {selectedLesson.subject}
                                    {selectedLesson.chapter_number && ` • Chapter ${selectedLesson.chapter_number}`}
                                </p>
                                {selectedLesson.ai_enhancement_status === 'completed' && (
                                    <span className="inline-block mt-1 px-2 py-1 bg-green-100 text-green-700 text-xs rounded-full">
                                        ✨ AI Enhanced
                                    </span>
                                )}
                            </div>
                            <div className="text-right">
                                <p className="text-sm text-gray-500">
                                    {selectedLesson.word_count} words
                                </p>
                                {selectedLesson.estimated_time && (
                                    <p className="text-xs text-gray-400">
                                        Est. {selectedLesson.estimated_time} min
                                    </p>
                                )}
                                <p className="text-xs text-gray-400">
                                    {selectedLesson.pdf_filename && `From: ${selectedLesson.pdf_filename}`}
                                </p>
                            </div>
                        </div>

                        {/* Enhanced Content Sections */}
                        {selectedLesson.ai_enhancement_status === 'completed' && selectedLesson.enhanced_content ? (
                            <div className="space-y-6">
                                {/* Learning Objectives */}
                                {selectedLesson.learning_objectives && selectedLesson.learning_objectives.length > 0 && (
                                    <div>
                                        <h5 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                                            🎯 Learning Objectives
                                        </h5>
                                        <ul className="space-y-1 text-sm text-gray-600">
                                            {selectedLesson.learning_objectives.map((objective, index) => (
                                                <li key={index} className="flex items-start gap-2">
                                                    <span className="text-primary-600 mt-1">•</span>
                                                    <span>{objective}</span>
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                )}

                                {/* Key Concepts */}
                                {selectedLesson.key_concepts && selectedLesson.key_concepts.length > 0 && (
                                    <div>
                                        <h5 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                                            🔑 Key Concepts
                                        </h5>
                                        <div className="space-y-2">
                                            {selectedLesson.key_concepts.map((concept, index) => (
                                                <div key={index} className="bg-gray-50 rounded p-3">
                                                    <div className="font-medium text-sm text-gray-800">{concept.term}</div>
                                                    <div className="text-sm text-gray-600 mt-1">{concept.definition}</div>
                                                </div>
                                            ))}
                                        </div>
                                    </div>
                                )}

                                {/* Enhanced Content */}
                                <div>
                                    <h5 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                                        📖 Enhanced Content
                                    </h5>
                                    <div className="prose prose-sm max-w-none max-h-96 overflow-y-auto bg-gray-50 rounded p-4">
                                        <div className="whitespace-pre-wrap">
                                            {selectedLesson.enhanced_content.enhanced_markdown || selectedLesson.cleaned_markdown}
                                        </div>
                                    </div>
                                </div>

                                {/* Practice Questions Preview */}
                                {selectedLesson.practice_questions && selectedLesson.practice_questions.length > 0 && (
                                    <div>
                                        <h5 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                                            ❓ Practice Questions ({selectedLesson.practice_questions.length})
                                        </h5>
                                        <div className="space-y-2 max-h-40 overflow-y-auto">
                                            {selectedLesson.practice_questions.slice(0, 3).map((question, index) => (
                                                <div key={index} className="bg-blue-50 rounded p-3">
                                                    <div className="text-sm font-medium text-blue-800">
                                                        Q{index + 1}: {question.question}
                                                    </div>
                                                    <div className="text-xs text-blue-600 mt-1">
                                                        Type: {question.type}
                                                    </div>
                                                </div>
                                            ))}
                                            {selectedLesson.practice_questions.length > 3 && (
                                                <div className="text-xs text-gray-500 text-center py-2">
                                                    ... and {selectedLesson.practice_questions.length - 3} more questions
                                                </div>
                                            )}
                                        </div>
                                    </div>
                                )}
                            </div>
                        ) : (
                            /* Show basic content if no AI enhancement */
                            <div className="prose prose-sm max-w-none max-h-96 overflow-y-auto">
                                <div className="whitespace-pre-wrap">
                                    {selectedLesson.cleaned_markdown}
                                </div>
                            </div>
                        )}

                        {selectedLesson.topic_tags && selectedLesson.topic_tags.length > 0 && (
                            <div className="pt-4 border-t">
                                <h5 className="text-sm font-medium text-gray-700 mb-2">Topics:</h5>
                                <div className="flex flex-wrap gap-2">
                                    {selectedLesson.topic_tags.map((tag, index) => (
                                        <span
                                            key={index}
                                            className="px-2 py-1 bg-primary-100 text-primary-700 text-xs rounded-full"
                                        >
                                            {tag}
                                        </span>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </Modal>
        </>
    );
};

export default LessonContentSelector;
