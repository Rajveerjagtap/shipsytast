import React, { useState, useEffect } from 'react';
import { BookOpen, Eye, CheckSquare, Square, ChevronDown, ChevronUp } from 'lucide-react';
import Card from '../ui/Card';
import Button from '../ui/Button';
import Select from '../ui/Select';
import Modal from '../ui/Modal';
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
}

interface IntegratedLessonSelectorProps {
    onContentSelected?: (content: string, useAutoContent: boolean) => void;
    selectedGrade?: number;
    selectedSubject?: string;
    className?: string;
}

const IntegratedLessonSelector: React.FC<IntegratedLessonSelectorProps> = ({
    onContentSelected,
    selectedGrade,
    selectedSubject,
    className = ''
}) => {
    const [isExpanded, setIsExpanded] = useState(false);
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

        if (isExpanded) {
            fetchSubjects();
        }
    }, [grade, isExpanded]);

    // Fetch available lessons when grade or subject changes
    useEffect(() => {
        const fetchLessons = async () => {
            if (!subject || !isExpanded) {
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
    }, [grade, subject, isExpanded]);

    // Handle lesson selection
    const handleLessonChange = (lessonId: string) => {
        setSelectedLessonId(lessonId);
        const lesson = availableLessons.find(l => l.id === lessonId);
        setSelectedLesson(lesson || null);

        if (lesson && useAutoContent) {
            onContentSelected?.(lesson.cleaned_markdown, true);
        }
    };

    // Handle auto content toggle
    const handleAutoContentToggle = () => {
        const newUseAutoContent = !useAutoContent;
        setUseAutoContent(newUseAutoContent);

        if (newUseAutoContent && selectedLesson) {
            onContentSelected?.(selectedLesson.cleaned_markdown, true);
        } else {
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
    const truncateText = (text: string, maxLength: number = 300) => {
        if (text.length <= maxLength) return text;
        return text.substring(0, maxLength) + '...';
    };

    return (
        <>
            <div className={`border rounded-lg ${className}`}>
                {/* Header - Always visible */}
                <div
                    className="flex items-center justify-between p-4 cursor-pointer hover:bg-gray-50"
                    onClick={() => setIsExpanded(!isExpanded)}
                >
                    <div className="flex items-center gap-3">
                        <BookOpen className="w-5 h-5 text-primary-600" />
                        <div>
                            <h4 className="font-medium text-gray-900">
                                Lesson Content Integration
                                {selectedLesson && useAutoContent && (
                                    <span className="ml-2 text-sm text-green-600">
                                        ✓ Using: {selectedLesson.lesson_title}
                                    </span>
                                )}
                            </h4>
                            <p className="text-sm text-gray-600">
                                {isExpanded
                                    ? 'Configure lesson content settings'
                                    : selectedLesson && useAutoContent
                                        ? `Grade ${selectedLesson.grade} • ${selectedLesson.subject}`
                                        : 'Optional: Use pre-uploaded NCERT content'
                                }
                            </p>
                        </div>
                    </div>
                    {isExpanded ? (
                        <ChevronUp className="w-5 h-5 text-gray-400" />
                    ) : (
                        <ChevronDown className="w-5 h-5 text-gray-400" />
                    )}
                </div>

                {/* Expanded Content */}
                {isExpanded && (
                    <div className="px-4 pb-4 border-t bg-gray-50">
                        <div className="space-y-4 mt-4">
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

                            {/* Selected Lesson Preview */}
                            {selectedLesson && (
                                <div className="bg-white rounded-lg p-4 border">
                                    <div className="flex items-center justify-between mb-3">
                                        <div>
                                            <h5 className="font-medium text-gray-900">{selectedLesson.lesson_title}</h5>
                                            <p className="text-sm text-gray-600">
                                                Grade {selectedLesson.grade} • {selectedLesson.subject}
                                                {selectedLesson.chapter_number && ` • Chapter ${selectedLesson.chapter_number}`}
                                            </p>
                                            <p className="text-sm text-gray-500">
                                                {selectedLesson.word_count} words
                                            </p>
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
                                    <div className="flex items-center gap-3 mb-3">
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
                                                Use this content for the assessment
                                            </span>
                                        </button>
                                    </div>

                                    {/* Content Preview */}
                                    {useAutoContent && (
                                        <div className="bg-gray-50 rounded p-3">
                                            <p className="text-xs text-gray-500 mb-2">Content Preview:</p>
                                            <div className="text-sm text-gray-700 max-h-20 overflow-hidden">
                                                {truncateText(selectedLesson.cleaned_markdown)}
                                            </div>
                                        </div>
                                    )}
                                </div>
                            )}

                            {/* No lessons available message */}
                            {subject && availableLessons.length === 0 && !loading && (
                                <div className="text-center py-6 text-gray-500">
                                    <BookOpen className="w-8 h-8 mx-auto mb-2 text-gray-300" />
                                    <p className="text-sm">No lesson content available for {subject} - Grade {grade}</p>
                                </div>
                            )}

                            {/* Loading state */}
                            {loading && (
                                <div className="text-center py-4">
                                    <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary-600 mx-auto"></div>
                                    <p className="text-sm text-gray-500 mt-2">Loading...</p>
                                </div>
                            )}
                        </div>
                    </div>
                )}
            </div>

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
                            </div>
                            <div className="text-right">
                                <p className="text-sm text-gray-500">
                                    {selectedLesson.word_count} words
                                </p>
                            </div>
                        </div>

                        <div className="prose prose-sm max-w-none max-h-96 overflow-y-auto">
                            <div className="whitespace-pre-wrap">
                                {selectedLesson.cleaned_markdown}
                            </div>
                        </div>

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

export default IntegratedLessonSelector;
