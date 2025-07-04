import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
    Upload, FileText, Filter, BookOpen,
    Trash2, Eye, Plus, AlertCircle, CheckCircle2
} from 'lucide-react';
import Layout from '../../components/layout/Layout';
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
}

interface LessonStats {
    total_lessons: number;
    lessons_by_teacher: number;
    grade_distribution: Array<{ grade: number; count: number }>;
    subject_distribution: Array<{ subject: string; count: number }>;
}

const LessonContentManager: React.FC = () => {
    const navigate = useNavigate();
    const [lessons, setLessons] = useState<LessonContent[]>([]);
    const [stats, setStats] = useState<LessonStats | null>(null);
    const [loading, setLoading] = useState(true);
    const [uploading, setUploading] = useState(false);
    const [showUploadModal, setShowUploadModal] = useState(false);
    const [showViewModal, setShowViewModal] = useState(false);
    const [selectedLesson, setSelectedLesson] = useState<LessonContent | null>(null);

    // Filter states
    const [filters, setFilters] = useState({
        grade: '',
        subject: '',
        chapter_number: '',
        search_query: ''
    });

    // Upload form states
    const [uploadForm, setUploadForm] = useState({
        grade: '',
        subject: '',
        lesson_title: '',
        chapter_number: '',
        file: null as File | null
    });

    const [uploadError, setUploadError] = useState('');

    // Grade and subject options
    const gradeOptions = [
        { value: '1', label: 'Grade 1' },
        { value: '2', label: 'Grade 2' },
        { value: '3', label: 'Grade 3' },
        { value: '4', label: 'Grade 4' },
        { value: '5', label: 'Grade 5' },
        { value: '6', label: 'Grade 6' },
        { value: '7', label: 'Grade 7' },
        { value: '8', label: 'Grade 8' },
        { value: '9', label: 'Grade 9' },
        { value: '10', label: 'Grade 10' },
        { value: '11', label: 'Grade 11' },
        { value: '12', label: 'Grade 12' }
    ];

    const subjectOptions = [
        { value: 'Mathematics', label: 'Mathematics' },
        { value: 'Science', label: 'Science' },
        { value: 'Physics', label: 'Physics' },
        { value: 'Chemistry', label: 'Chemistry' },
        { value: 'Biology', label: 'Biology' },
        { value: 'History', label: 'History' },
        { value: 'Geography', label: 'Geography' },
        { value: 'English', label: 'English' },
        { value: 'Hindi', label: 'Hindi' },
        { value: 'Social Science', label: 'Social Science' },
        { value: 'Computer Science', label: 'Computer Science' }
    ];

    useEffect(() => {
        fetchLessons();
        fetchStats();
    }, [filters]);

    const fetchLessons = async () => {
        try {
            setLoading(true);
            const queryParams = new URLSearchParams();

            if (filters.grade) queryParams.append('grade', filters.grade);
            if (filters.subject) queryParams.append('subject', filters.subject);
            if (filters.chapter_number) queryParams.append('chapter_number', filters.chapter_number);
            if (filters.search_query) queryParams.append('search_query', filters.search_query);

            queryParams.append('teacher_id', '1'); // TODO: Get from auth context

            const response = await fetch(`${API_BASE_URL}/lesson-content?${queryParams}`);
            if (!response.ok) {
                throw new Error('Failed to fetch lessons');
            }

            const data = await response.json();
            setLessons(data);
        } catch (error) {
            console.error('Error fetching lessons:', error);
        } finally {
            setLoading(false);
        }
    };

    const fetchStats = async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/lesson-content/stats/summary?teacher_id=1`);
            if (response.ok) {
                const data = await response.json();
                setStats(data);
            }
        } catch (error) {
            console.error('Error fetching stats:', error);
        }
    };

    const handleUpload = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!uploadForm.file || !uploadForm.grade || !uploadForm.subject || !uploadForm.lesson_title) {
            setUploadError('Please fill in all required fields and select a PDF file');
            return;
        }

        setUploading(true);
        setUploadError('');

        try {
            const formData = new FormData();
            formData.append('file', uploadForm.file);
            formData.append('grade', uploadForm.grade);
            formData.append('subject', uploadForm.subject);
            formData.append('lesson_title', uploadForm.lesson_title);
            formData.append('teacher_id', '1'); // TODO: Get from auth context

            if (uploadForm.chapter_number) {
                formData.append('chapter_number', uploadForm.chapter_number);
            }

            const response = await fetch(`${API_BASE_URL}/lesson-content/upload`, {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Upload failed');
            }

            const newLesson = await response.json();
            setLessons(prev => [newLesson, ...prev]);
            setShowUploadModal(false);
            setUploadForm({
                grade: '',
                subject: '',
                lesson_title: '',
                chapter_number: '',
                file: null
            });

            // Refresh stats
            fetchStats();

        } catch (error) {
            console.error('Upload error:', error);
            setUploadError(error instanceof Error ? error.message : 'Upload failed');
        } finally {
            setUploading(false);
        }
    };

    const handleDeleteLesson = async (lessonId: string) => {
        if (!confirm('Are you sure you want to delete this lesson? This action cannot be undone.')) {
            return;
        }

        try {
            const response = await fetch(`${API_BASE_URL}/lesson-content/${lessonId}?teacher_id=1`, {
                method: 'DELETE',
            });

            if (!response.ok) {
                throw new Error('Failed to delete lesson');
            }

            setLessons(prev => prev.filter(lesson => lesson.id !== lessonId));
            fetchStats(); // Refresh stats

        } catch (error) {
            console.error('Delete error:', error);
            alert('Failed to delete lesson. Please try again.');
        }
    };

    const handleViewLesson = (lesson: LessonContent) => {
        setSelectedLesson(lesson);
        setShowViewModal(true);
    };

    const formatDate = (dateString: string) => {
        return new Date(dateString).toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    };

    const getStatusIcon = (status: string) => {
        switch (status) {
            case 'completed':
                return <CheckCircle2 className="w-4 h-4 text-green-500" />;
            case 'failed':
                return <AlertCircle className="w-4 h-4 text-red-500" />;
            default:
                return <AlertCircle className="w-4 h-4 text-yellow-500" />;
        }
    };

    return (
        <Layout>
            <div className="space-y-8">
                {/* Header */}
                <div className="flex justify-between items-center">
                    <div>
                        <h1 className="text-3xl font-bold text-gray-900">Lesson Content Manager</h1>
                        <p className="text-gray-600 mt-2">
                            Upload and manage NCERT PDF content for structured lesson creation
                        </p>
                    </div>
                    <Button
                        onClick={() => setShowUploadModal(true)}
                        icon={Plus}
                        className="bg-primary-600 hover:bg-primary-700"
                    >
                        Upload New PDF
                    </Button>
                </div>

                {/* Statistics Cards */}
                {stats && (
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                        <Card className="text-center">
                            <div className="flex items-center justify-center w-12 h-12 bg-blue-100 rounded-lg mx-auto mb-3">
                                <BookOpen className="w-6 h-6 text-blue-600" />
                            </div>
                            <div className="text-2xl font-bold text-gray-900">{stats.total_lessons}</div>
                            <div className="text-sm text-gray-600">Total Lessons</div>
                        </Card>

                        <Card className="text-center">
                            <div className="flex items-center justify-center w-12 h-12 bg-green-100 rounded-lg mx-auto mb-3">
                                <FileText className="w-6 h-6 text-green-600" />
                            </div>
                            <div className="text-2xl font-bold text-gray-900">{stats.lessons_by_teacher}</div>
                            <div className="text-sm text-gray-600">Your Lessons</div>
                        </Card>

                        <Card className="text-center">
                            <div className="flex items-center justify-center w-12 h-12 bg-purple-100 rounded-lg mx-auto mb-3">
                                <Filter className="w-6 h-6 text-purple-600" />
                            </div>
                            <div className="text-2xl font-bold text-gray-900">{stats.grade_distribution.length}</div>
                            <div className="text-sm text-gray-600">Grades Covered</div>
                        </Card>

                        <Card className="text-center">
                            <div className="flex items-center justify-center w-12 h-12 bg-orange-100 rounded-lg mx-auto mb-3">
                                <BookOpen className="w-6 h-6 text-orange-600" />
                            </div>
                            <div className="text-2xl font-bold text-gray-900">{stats.subject_distribution.length}</div>
                            <div className="text-sm text-gray-600">Subjects</div>
                        </Card>
                    </div>
                )}

                {/* Filters */}
                <Card>
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-4">
                        <Select
                            label="Grade"
                            value={filters.grade}
                            onChange={(e) => setFilters(prev => ({ ...prev, grade: e.target.value }))}
                            options={gradeOptions}
                            placeholder="All Grades"
                        />

                        <Select
                            label="Subject"
                            value={filters.subject}
                            onChange={(e) => setFilters(prev => ({ ...prev, subject: e.target.value }))}
                            options={subjectOptions}
                            placeholder="All Subjects"
                        />

                        <Input
                            label="Chapter Number"
                            type="number"
                            value={filters.chapter_number}
                            onChange={(e) => setFilters(prev => ({ ...prev, chapter_number: e.target.value }))}
                            placeholder="Chapter #"
                        />

                        <Input
                            label="Search"
                            value={filters.search_query}
                            onChange={(e) => setFilters(prev => ({ ...prev, search_query: e.target.value }))}
                            placeholder="Search lessons..."
                        />
                    </div>

                    <div className="flex justify-end">
                        <Button
                            variant="outline"
                            onClick={() => setFilters({ grade: '', subject: '', chapter_number: '', search_query: '' })}
                        >
                            Clear Filters
                        </Button>
                    </div>
                </Card>

                {/* Lessons List */}
                <div className="space-y-4">
                    {loading ? (
                        <div className="text-center py-8">
                            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto"></div>
                            <p className="text-gray-600 mt-2">Loading lessons...</p>
                        </div>
                    ) : lessons.length === 0 ? (
                        <Card className="text-center py-8">
                            <FileText className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                            <h3 className="text-lg font-medium text-gray-900 mb-2">No lessons found</h3>
                            <p className="text-gray-600 mb-4">Upload your first PDF to get started</p>
                            <Button onClick={() => setShowUploadModal(true)} icon={Upload}>
                                Upload PDF
                            </Button>
                        </Card>
                    ) : (
                        lessons.map((lesson) => (
                            <Card key={lesson.id} hover className="p-6">
                                <div className="flex items-start justify-between">
                                    <div className="flex-1 min-w-0">
                                        <div className="flex items-center space-x-2 mb-2">
                                            <h3 className="text-lg font-semibold text-gray-900 truncate">
                                                {lesson.lesson_title}
                                            </h3>
                                            {getStatusIcon(lesson.extraction_status)}
                                        </div>

                                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm text-gray-600 mb-3">
                                            <div>
                                                <span className="font-medium">Grade:</span> {lesson.grade}
                                            </div>
                                            <div>
                                                <span className="font-medium">Subject:</span> {lesson.subject}
                                            </div>
                                            {lesson.chapter_number && (
                                                <div>
                                                    <span className="font-medium">Chapter:</span> {lesson.chapter_number}
                                                </div>
                                            )}
                                            <div>
                                                <span className="font-medium">Words:</span> {lesson.word_count.toLocaleString()}
                                            </div>
                                        </div>

                                        <div className="text-sm text-gray-500 mb-2">
                                            {lesson.pdf_filename && (
                                                <span className="mr-4">📄 {lesson.pdf_filename}</span>
                                            )}
                                            <span>Uploaded: {formatDate(lesson.created_at)}</span>
                                        </div>

                                        {lesson.topic_tags && lesson.topic_tags.length > 0 && (
                                            <div className="flex flex-wrap gap-1">
                                                {lesson.topic_tags.slice(0, 3).map((tag, index) => (
                                                    <span
                                                        key={index}
                                                        className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded-full"
                                                    >
                                                        {tag}
                                                    </span>
                                                ))}
                                                {lesson.topic_tags.length > 3 && (
                                                    <span className="px-2 py-1 bg-gray-100 text-gray-600 text-xs rounded-full">
                                                        +{lesson.topic_tags.length - 3} more
                                                    </span>
                                                )}
                                            </div>
                                        )}
                                    </div>

                                    <div className="flex items-center space-x-2 ml-4">
                                        <Button
                                            variant="ghost"
                                            size="sm"
                                            icon={Eye}
                                            onClick={() => handleViewLesson(lesson)}
                                        >
                                            View
                                        </Button>

                                        <Button
                                            variant="ghost"
                                            size="sm"
                                            icon={Trash2}
                                            onClick={() => handleDeleteLesson(lesson.id)}
                                            className="text-red-600 hover:text-red-700"
                                        >
                                            Delete
                                        </Button>
                                    </div>
                                </div>
                            </Card>
                        ))
                    )}
                </div>

                {/* Upload Modal */}
                <Modal
                    isOpen={showUploadModal}
                    onClose={() => setShowUploadModal(false)}
                    title="Upload NCERT PDF"
                    size="lg"
                >
                    <form onSubmit={handleUpload} className="space-y-4">
                        {uploadError && (
                            <div className="p-3 bg-red-100 border border-red-400 text-red-700 rounded-lg">
                                {uploadError}
                            </div>
                        )}

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <Select
                                label="Grade *"
                                value={uploadForm.grade}
                                onChange={(e) => setUploadForm(prev => ({ ...prev, grade: e.target.value }))}
                                options={gradeOptions}
                                placeholder="Select Grade"
                                required
                            />

                            <Select
                                label="Subject *"
                                value={uploadForm.subject}
                                onChange={(e) => setUploadForm(prev => ({ ...prev, subject: e.target.value }))}
                                options={subjectOptions}
                                placeholder="Select Subject"
                                required
                            />
                        </div>

                        <Input
                            label="Lesson Title *"
                            value={uploadForm.lesson_title}
                            onChange={(e) => setUploadForm(prev => ({ ...prev, lesson_title: e.target.value }))}
                            placeholder="Enter lesson title"
                            required
                        />

                        <Input
                            label="Chapter Number (Optional)"
                            type="number"
                            value={uploadForm.chapter_number}
                            onChange={(e) => setUploadForm(prev => ({ ...prev, chapter_number: e.target.value }))}
                            placeholder="Chapter number"
                        />

                        <div className="space-y-2">
                            <label className="block text-sm font-medium text-gray-700">
                                PDF File *
                            </label>
                            <input
                                type="file"
                                accept=".pdf"
                                onChange={(e) => setUploadForm(prev => ({
                                    ...prev,
                                    file: e.target.files?.[0] || null
                                }))}
                                className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-primary-50 file:text-primary-700 hover:file:bg-primary-100"
                                required
                            />
                            <p className="text-xs text-gray-500">
                                Maximum file size: 10MB. Only PDF files are allowed.
                            </p>
                        </div>

                        <div className="flex justify-end space-x-3 pt-4">
                            <Button
                                type="button"
                                variant="outline"
                                onClick={() => setShowUploadModal(false)}
                                disabled={uploading}
                            >
                                Cancel
                            </Button>
                            <Button
                                type="submit"
                                loading={uploading}
                                disabled={uploading}
                                icon={Upload}
                            >
                                Upload & Process
                            </Button>
                        </div>
                    </form>
                </Modal>

                {/* View Lesson Modal */}
                <Modal
                    isOpen={showViewModal}
                    onClose={() => setShowViewModal(false)}
                    title={selectedLesson?.lesson_title || 'Lesson Content'}
                    size="xl"
                >
                    {selectedLesson && (
                        <div className="space-y-4">
                            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 p-4 bg-gray-50 rounded-lg text-sm">
                                <div>
                                    <span className="font-medium">Grade:</span> {selectedLesson.grade}
                                </div>
                                <div>
                                    <span className="font-medium">Subject:</span> {selectedLesson.subject}
                                </div>
                                {selectedLesson.chapter_number && (
                                    <div>
                                        <span className="font-medium">Chapter:</span> {selectedLesson.chapter_number}
                                    </div>
                                )}
                                <div>
                                    <span className="font-medium">Words:</span> {selectedLesson.word_count.toLocaleString()}
                                </div>
                            </div>

                            <div className="max-h-96 overflow-y-auto prose prose-sm max-w-none">
                                <div dangerouslySetInnerHTML={{
                                    __html: selectedLesson.cleaned_markdown.replace(/\n/g, '<br/>')
                                }} />
                            </div>
                        </div>
                    )}
                </Modal>
            </div>
        </Layout>
    );
};

export default LessonContentManager;
