import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Upload, BookOpen, Plus, Eye, Trash2, Filter, CheckCircle, AlertCircle, Loader, Sparkles } from 'lucide-react';
import Layout from '../../components/layout/Layout';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import Select from '../../components/ui/Select';
import LessonContentSelector from '../../components/ui/LessonContentSelector';
import ContentGenerator from '../../components/ui/ContentGenerator';
import Modal from '../../components/ui/Modal';
import { API_ENDPOINTS, LessonContent } from '../../config/api';

const translations = {
    en: {
        back: "Back to Dashboard",
        lessonContent: "Lesson Content Management",
        description: "Upload, manage and preview lesson content from NCERT educational PDFs.",
        uploadNew: "Upload New Content",
        browseContent: "Browse & Preview Content",
        selectLesson: "Select & Use Lesson Content",
        generateContent: "Generate AI Content",
        filterBy: "Filter By",
        gradeLevel: "Grade Level",
        subject: "Subject",
        allGrades: "All Grades",
        allSubjects: "All Subjects",
        uploadSection: "Upload New Lesson Content",
        uploadDesc: "Upload NCERT PDF files to extract and store lesson content for assessments.",
        selectFile: "Select PDF File",
        processingStatus: "Processing Status",
        browseSection: "Browse Existing Content",
        browseDesc: "View and manage previously uploaded lesson content.",
        previewContent: "Preview Content",
        deleteContent: "Delete Content",
        noContent: "No Content Available",
        noContentDesc: "Upload some lesson content to get started.",
        contentSelector: "Lesson Content Selector",
        selectorDesc: "Select content for use in your assessments.",
        switchToHindi: "Switch to Hindi",
        switchToEnglish: "Switch to English"
    },
    hi: {
        back: "डैशबोर्ड पर वापस जाएं",
        lessonContent: "पाठ सामग्री प्रबंधन",
        description: "NCERT शैक्षिक PDF से पाठ सामग्री अपलोड, प्रबंधित और पूर्वावलोकन करें।",
        uploadNew: "नई सामग्री अपलोड करें",
        browseContent: "सामग्री ब्राउज़ और पूर्वावलोकन करें",
        selectLesson: "पाठ सामग्री चुनें और उपयोग करें",
        generateContent: "AI सामग्री उत्पन्न करें",
        filterBy: "फ़िल्टर करें",
        gradeLevel: "कक्षा स्तर",
        subject: "विषय",
        allGrades: "सभी कक्षाएं",
        allSubjects: "सभी विषय",
        uploadSection: "नई पाठ सामग्री अपलोड करें",
        uploadDesc: "मूल्यांकन के लिए पाठ सामग्री निकालने और संग्रहीत करने हेतु NCERT PDF फ़ाइलें अपलोड करें।",
        selectFile: "PDF फ़ाइल चुनें",
        processingStatus: "प्रसंस्करण स्थिति",
        browseSection: "मौजूदा सामग्री ब्राउज़ करें",
        browseDesc: "पहले से अपलोड की गई पाठ सामग्री देखें और प्रबंधित करें।",
        previewContent: "सामग्री पूर्वावलोकन",
        deleteContent: "सामग्री हटाएं",
        noContent: "कोई सामग्री उपलब्ध नहीं",
        noContentDesc: "शुरुआत के लिए कुछ पाठ सामग्री अपलोड करें।",
        contentSelector: "पाठ सामग्री चयनकर्ता",
        selectorDesc: "अपने मूल्यांकन में उपयोग के लिए सामग्री चुनें।",
        switchToHindi: "हिंदी में बदलें",
        switchToEnglish: "अंग्रेज़ी में बदलें"
    }
};

const LessonContentDashboard: React.FC = () => {
    const navigate = useNavigate();
    const fileInputRef = useRef<HTMLInputElement>(null);

    const [lang, setLang] = useState<'en' | 'hi'>('en');
    const [activeTab, setActiveTab] = useState<'upload' | 'browse' | 'select' | 'generate'>('browse');
    const [selectedGrade, setSelectedGrade] = useState<string>('');
    const [selectedSubject, setSelectedSubject] = useState<string>('');
    const [showPreviewModal, setShowPreviewModal] = useState(false);
    const [previewContent, setPreviewContent] = useState<any>(null);
    const [selectedLessonForGeneration, setSelectedLessonForGeneration] = useState<LessonContent | null>(null);

    // Upload state
    const [uploadFile, setUploadFile] = useState<File | null>(null);
    const [uploading, setUploading] = useState(false);
    const [uploadProgress, setUploadProgress] = useState<string>('');
    const [uploadFormData, setUploadFormData] = useState({
        grade: 10,
        subject: '',
        lesson_title: '',
        chapter_number: ''
    });

    // Lesson content state
    const [lessonContents, setLessonContents] = useState<LessonContent[]>([]);
    const [loading, setLoading] = useState(false);
    const [refreshKey, setRefreshKey] = useState(0); // Used to force refresh of LessonContentSelector

    const t = translations[lang];

    // Load lesson content on component mount
    useEffect(() => {
        loadLessonContent();
    }, [selectedGrade, selectedSubject]);

    const loadLessonContent = async () => {
        setLoading(true);
        try {
            let url = `${API_ENDPOINTS.getLessonContent}?teacher_id=1&limit=20`;

            if (selectedGrade) {
                url += `&grade=${selectedGrade}`;
            }
            if (selectedSubject) {
                url += `&subject=${encodeURIComponent(selectedSubject)}`;
            }

            const response = await fetch(url);
            if (response.ok) {
                const data = await response.json();
                setLessonContents(data);
            } else {
                console.error('Failed to load lesson content');
            }
        } catch (error) {
            console.error('Error loading lesson content:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
        const file = event.target.files?.[0];
        if (file) {
            if (file.type !== 'application/pdf') {
                alert('Please select a PDF file');
                return;
            }
            if (file.size > 10 * 1024 * 1024) { // 10MB limit
                alert('File size must be less than 10MB');
                return;
            }
            setUploadFile(file);
            setUploadFormData(prev => ({
                ...prev,
                lesson_title: file.name.replace('.pdf', '')
            }));
        }
    };

    const handleUploadFormChange = (field: string, value: string | number) => {
        setUploadFormData(prev => ({
            ...prev,
            [field]: value
        }));
    };

    const handleUpload = async () => {
        if (!uploadFile || !uploadFormData.subject || !uploadFormData.lesson_title) {
            alert('Please fill in all required fields and select a file');
            return;
        }

        setUploading(true);
        setUploadProgress('Uploading and processing PDF...');

        try {
            const formData = new FormData();
            formData.append('file', uploadFile);
            formData.append('grade', uploadFormData.grade.toString());
            formData.append('subject', uploadFormData.subject);
            formData.append('lesson_title', uploadFormData.lesson_title);
            formData.append('teacher_id', '1'); // Mock teacher ID

            if (uploadFormData.chapter_number) {
                formData.append('chapter_number', uploadFormData.chapter_number);
            }

            const response = await fetch(API_ENDPOINTS.uploadLessonContent, {
                method: 'POST',
                body: formData
            });

            if (response.ok) {
                const result = await response.json();
                setUploadProgress('Upload successful!');

                // Reset form
                setUploadFile(null);
                setUploadFormData({
                    grade: 10,
                    subject: '',
                    lesson_title: '',
                    chapter_number: ''
                });

                // Clear file input
                if (fileInputRef.current) {
                    fileInputRef.current.value = '';
                }

                // Reload lesson content
                loadLessonContent();

                // Force refresh the LessonContentSelector component
                setRefreshKey(prev => prev + 1);

                // Show enhanced success message with details
                setUploadProgress(`✅ Upload successful! "${result.lesson_title}" is now available in all sections.`);

                // Switch to browse tab to show the uploaded content
                setActiveTab('browse');

                // Show success message for longer
                setTimeout(() => {
                    setUploadProgress('');
                }, 5000);
            } else {
                const error = await response.json();
                throw new Error(error.detail || 'Upload failed');
            }
        } catch (error) {
            console.error('Upload error:', error);
            setUploadProgress(`Upload failed: ${error instanceof Error ? error.message : 'Unknown error'}`);
            setTimeout(() => {
                setUploadProgress('');
            }, 5000);
        } finally {
            setUploading(false);
        }
    };

    const handlePreviewContent = (content: LessonContent) => {
        setPreviewContent(content);
        setShowPreviewModal(true);
    };

    const handleDeleteContent = async (contentId: string) => {
        if (confirm('Are you sure you want to delete this lesson content?')) {
            try {
                const response = await fetch(API_ENDPOINTS.deleteLessonContent(contentId), {
                    method: 'DELETE'
                });

                if (response.ok) {
                    // Reload lesson content
                    loadLessonContent();
                } else {
                    alert('Failed to delete content');
                }
            } catch (error) {
                console.error('Delete error:', error);
                alert('Error deleting content');
            }
        }
    };

    const gradeOptions = [
        { value: '', label: 'All Grades' },
        { value: '6', label: 'Grade 6' },
        { value: '7', label: 'Grade 7' },
        { value: '8', label: 'Grade 8' },
        { value: '9', label: 'Grade 9' },
        { value: '10', label: 'Grade 10' },
        { value: '11', label: 'Grade 11' },
        { value: '12', label: 'Grade 12' }
    ];

    const subjectOptions = [
        { value: '', label: 'All Subjects' },
        { value: 'Mathematics', label: 'Mathematics' },
        { value: 'Science', label: 'Science' },
        { value: 'Social Science', label: 'Social Science' },
        { value: 'English', label: 'English' },
        { value: 'Hindi', label: 'Hindi' }
    ];

    const renderUploadSection = () => (
        <Card className="p-6">
            <div className="flex items-center gap-3 mb-6">
                <Upload className="w-6 h-6 text-primary-600" />
                <div>
                    <h3 className="text-xl font-semibold text-gray-900">{t.uploadSection}</h3>
                    <p className="text-gray-600">{t.uploadDesc}</p>
                </div>
            </div>

            <div className="space-y-6">
                {/* File Upload Section */}
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center">
                    <Upload className="w-12 h-12 mx-auto mb-4 text-gray-400" />
                    <p className="text-lg font-medium text-gray-900 mb-2">{t.selectFile}</p>
                    <p className="text-sm text-gray-500 mb-4">
                        {uploadFile ? `Selected: ${uploadFile.name}` : 'Drag and drop your NCERT PDF files here, or click to browse'}
                    </p>
                    <input
                        ref={fileInputRef}
                        type="file"
                        accept=".pdf"
                        onChange={handleFileSelect}
                        className="hidden"
                    />
                    <Button
                        variant="outline"
                        icon={Plus}
                        onClick={() => fileInputRef.current?.click()}
                    >
                        Browse Files
                    </Button>
                </div>

                {/* Upload Form */}
                {uploadFile && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Grade Level *
                            </label>
                            <select
                                value={uploadFormData.grade}
                                onChange={(e) => handleUploadFormChange('grade', parseInt(e.target.value))}
                                className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                            >
                                {[6, 7, 8, 9, 10, 11, 12].map(grade => (
                                    <option key={grade} value={grade}>Grade {grade}</option>
                                ))}
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Subject *
                            </label>
                            <input
                                type="text"
                                value={uploadFormData.subject}
                                onChange={(e) => handleUploadFormChange('subject', e.target.value)}
                                placeholder="e.g., Mathematics, Science"
                                className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                                required
                            />
                        </div>

                        <div className="md:col-span-2">
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Lesson Title *
                            </label>
                            <input
                                type="text"
                                value={uploadFormData.lesson_title}
                                onChange={(e) => handleUploadFormChange('lesson_title', e.target.value)}
                                placeholder="e.g., Real Numbers and Their Properties"
                                className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                                required
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Chapter Number (Optional)
                            </label>
                            <input
                                type="number"
                                value={uploadFormData.chapter_number}
                                onChange={(e) => handleUploadFormChange('chapter_number', e.target.value)}
                                placeholder="e.g., 1"
                                className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                                min="1"
                                max="20"
                            />
                        </div>

                        <div className="flex items-end">
                            <Button
                                onClick={handleUpload}
                                disabled={uploading || !uploadFormData.subject || !uploadFormData.lesson_title}
                                loading={uploading}
                                className="w-full"
                            >
                                {uploading ? 'Processing...' : 'Upload & Process PDF'}
                            </Button>
                        </div>
                    </div>
                )}

                {/* Upload Progress */}
                {uploadProgress && (
                    <div className={`p-4 rounded-lg ${uploadProgress.includes('successful') ? 'bg-green-50 text-green-700' :
                        uploadProgress.includes('failed') ? 'bg-red-50 text-red-700' :
                            'bg-blue-50 text-blue-700'
                        }`}>
                        <div className="flex items-center gap-2">
                            {uploadProgress.includes('successful') ? (
                                <CheckCircle className="w-5 h-5" />
                            ) : uploadProgress.includes('failed') ? (
                                <AlertCircle className="w-5 h-5" />
                            ) : (
                                <Loader className="w-5 h-5 animate-spin" />
                            )}
                            <p className="font-medium">{uploadProgress}</p>
                        </div>
                    </div>
                )}

                <div className="bg-blue-50 p-4 rounded-lg">
                    <h4 className="font-medium text-blue-900 mb-2">{t.processingStatus}</h4>
                    <p className="text-sm text-blue-700">
                        Files will be processed automatically to extract text content and create markdown format.
                        Processing typically takes 1-2 minutes per PDF.
                    </p>
                </div>
            </div>
        </Card>
    );

    const renderBrowseSection = () => (
        <Card className="p-6">
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                    <BookOpen className="w-6 h-6 text-primary-600" />
                    <div>
                        <h3 className="text-xl font-semibold text-gray-900">{t.browseSection}</h3>
                        <p className="text-gray-600">{t.browseDesc}</p>
                    </div>
                </div>

                <div className="flex items-center gap-3">
                    <Filter className="w-5 h-5 text-gray-400" />
                    <span className="text-sm font-medium text-gray-700">{t.filterBy}:</span>
                    <Select
                        value={selectedGrade}
                        onChange={(value) => setSelectedGrade(value)}
                        options={gradeOptions}
                        placeholder={t.gradeLevel}
                        className="w-32"
                    />
                    <Select
                        value={selectedSubject}
                        onChange={(value) => setSelectedSubject(value)}
                        options={subjectOptions}
                        placeholder={t.subject}
                        className="w-40"
                    />
                </div>
            </div>

            {/* Lesson Content List */}
            {loading ? (
                <div className="text-center py-12">
                    <Loader className="w-8 h-8 mx-auto mb-4 text-primary-600 animate-spin" />
                    <p className="text-gray-600">Loading lesson content...</p>
                </div>
            ) : lessonContents.length > 0 ? (
                <div className="space-y-4">
                    {lessonContents.map((content) => (
                        <div key={content.id} className="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                            <div className="flex items-start justify-between">
                                <div className="flex-1">
                                    <h4 className="text-lg font-semibold text-gray-900 mb-1">
                                        {content.lesson_title}
                                    </h4>
                                    <div className="flex items-center gap-4 text-sm text-gray-600 mb-2">
                                        <span className="bg-primary-100 text-primary-800 px-2 py-1 rounded">
                                            Grade {content.grade}
                                        </span>
                                        <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded">
                                            {content.subject}
                                        </span>
                                        {content.chapter_number && (
                                            <span className="bg-gray-100 text-gray-800 px-2 py-1 rounded">
                                                Chapter {content.chapter_number}
                                            </span>
                                        )}
                                        <span className="text-gray-500">
                                            {content.word_count} words
                                        </span>
                                    </div>
                                    <p className="text-sm text-gray-600 mb-2">
                                        Uploaded: {new Date(content.created_at).toLocaleDateString()}
                                    </p>
                                    {content.pdf_filename && (
                                        <p className="text-xs text-gray-500">
                                            Source: {content.pdf_filename}
                                        </p>
                                    )}
                                </div>
                                <div className="flex items-center gap-2 ml-4">
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        icon={Eye}
                                        onClick={() => handlePreviewContent(content)}
                                    >
                                        Preview
                                    </Button>
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        icon={Trash2}
                                        onClick={() => handleDeleteContent(content.id)}
                                        className="text-red-600 hover:text-red-700 hover:bg-red-50"
                                    >
                                        Delete
                                    </Button>
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            ) : (
                <div className="text-center py-12">
                    <BookOpen className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                    <h4 className="text-lg font-medium text-gray-900 mb-2">{t.noContent}</h4>
                    <p className="text-gray-500 mb-6">{t.noContentDesc}</p>
                    <Button
                        onClick={() => setActiveTab('upload')}
                        icon={Upload}
                    >
                        Upload Content
                    </Button>
                </div>
            )}
        </Card>
    );

    const renderSelectSection = () => (
        <Card className="p-6">
            <div className="flex items-center gap-3 mb-6">
                <BookOpen className="w-6 h-6 text-primary-600" />
                <div>
                    <h3 className="text-xl font-semibold text-gray-900">{t.contentSelector}</h3>
                    <p className="text-gray-600">{t.selectorDesc}</p>
                </div>
            </div>

            {/* Show refresh notification if content was just uploaded */}
            {refreshKey > 0 && (
                <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-lg">
                    <div className="flex items-center gap-2 text-green-700">
                        <CheckCircle className="w-4 h-4" />
                        <p className="text-sm font-medium">
                            Content updated! Your newly uploaded lesson is now available for selection.
                        </p>
                    </div>
                </div>
            )}

            <LessonContentSelector
                key={refreshKey} // Force re-mount when refreshKey changes
                onContentSelected={(content, useContent) => {
                    console.log('Content selected:', { content, useContent });
                }}
            />
        </Card>
    );

    const renderGenerateSection = () => (
        <div className="space-y-6">
            <Card className="p-6">
                <div className="flex items-center gap-3 mb-6">
                    <Sparkles className="w-6 h-6 text-purple-600" />
                    <div>
                        <h3 className="text-xl font-semibold text-gray-900">AI Content Generation</h3>
                        <p className="text-gray-600">
                            Generate enhanced educational content from your PDF lessons with AI assistance.
                        </p>
                    </div>
                </div>

                {/* Lesson Selection for Generation */}
                <div className="mb-6">
                    <h4 className="text-lg font-medium text-gray-900 mb-4">
                        Step 1: Select a Lesson to Enhance
                    </h4>

                    {lessonContents.length === 0 ? (
                        <div className="text-center py-8">
                            <BookOpen className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                            <h3 className="text-lg font-medium text-gray-900 mb-2">No Lessons Available</h3>
                            <p className="text-gray-600 mb-4">
                                You need to upload PDF content first before generating enhanced materials.
                            </p>
                            <Button
                                onClick={() => setActiveTab('upload')}
                                icon={Upload}
                            >
                                Upload PDF Content
                            </Button>
                        </div>
                    ) : (
                        <div className="grid gap-4 max-h-64 overflow-y-auto">
                            {lessonContents.map((lesson) => (
                                <div
                                    key={lesson.id}
                                    className={`p-4 border rounded-lg cursor-pointer transition-colors ${selectedLessonForGeneration?.id === lesson.id
                                            ? 'border-purple-300 bg-purple-50'
                                            : 'border-gray-200 hover:border-gray-300'
                                        }`}
                                    onClick={() => setSelectedLessonForGeneration(lesson)}
                                >
                                    <div className="flex items-start justify-between">
                                        <div>
                                            <h4 className="font-medium text-gray-900">{lesson.lesson_title}</h4>
                                            <p className="text-sm text-gray-600 mt-1">
                                                Grade {lesson.grade} • {lesson.subject}
                                            </p>
                                            <p className="text-xs text-gray-500 mt-1">
                                                {lesson.word_count} words • {lesson.pdf_filename}
                                            </p>
                                        </div>
                                        {selectedLessonForGeneration?.id === lesson.id && (
                                            <CheckCircle className="w-5 h-5 text-purple-600" />
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Content Generation Section */}
                {selectedLessonForGeneration && (
                    <div>
                        <h4 className="text-lg font-medium text-gray-900 mb-4">
                            Step 2: Generate Enhanced Content
                        </h4>
                        <ContentGenerator
                            lessonContent={selectedLessonForGeneration}
                            onContentGenerated={(content) => {
                                console.log('Content generated:', content);
                                // You could show a success message or redirect here
                            }}
                        />
                    </div>
                )}
            </Card>
        </div>
    );

    return (
        <Layout>
            <div className="max-w-7xl mx-auto space-y-8">
                <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                        <Button
                            variant="ghost"
                            onClick={() => navigate('/teacher')}
                            icon={ArrowLeft}
                        >
                            {t.back}
                        </Button>
                        <div>
                            <h1 className="text-2xl font-bold text-gray-900">{t.lessonContent}</h1>
                            <p className="text-gray-600">{t.description}</p>
                        </div>
                    </div>
                    <button
                        className="px-4 py-2 rounded bg-gray-200 hover:bg-gray-300 text-sm"
                        onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}
                    >
                        {lang === 'en' ? t.switchToHindi : t.switchToEnglish}
                    </button>
                </div>

                {/* Tab Navigation */}
                <div className="flex space-x-1 bg-gray-100 p-1 rounded-lg">
                    <Button
                        variant={activeTab === 'browse' ? 'primary' : 'ghost'}
                        onClick={() => setActiveTab('browse')}
                        icon={BookOpen}
                        className="flex-1"
                    >
                        {t.browseContent}
                    </Button>
                    <Button
                        variant={activeTab === 'upload' ? 'primary' : 'ghost'}
                        onClick={() => setActiveTab('upload')}
                        icon={Upload}
                        className="flex-1"
                    >
                        {t.uploadNew}
                    </Button>
                    <Button
                        variant={activeTab === 'select' ? 'primary' : 'ghost'}
                        onClick={() => setActiveTab('select')}
                        icon={Plus}
                        className="flex-1"
                    >
                        {t.selectLesson}
                    </Button>
                    <Button
                        variant={activeTab === 'generate' ? 'primary' : 'ghost'}
                        onClick={() => setActiveTab('generate')}
                        icon={Sparkles}
                        className="flex-1"
                    >
                        {t.generateContent}
                    </Button>
                </div>

                {/* Tab Content */}
                {activeTab === 'upload' && renderUploadSection()}
                {activeTab === 'browse' && renderBrowseSection()}
                {activeTab === 'select' && renderSelectSection()}
                {activeTab === 'generate' && renderGenerateSection()}

                {/* Preview Modal */}
                {showPreviewModal && previewContent && (
                    <Modal
                        isOpen={showPreviewModal}
                        onClose={() => setShowPreviewModal(false)}
                        title={previewContent.lesson_title}
                    >
                        <div className="max-h-96 overflow-y-auto">
                            <div className="prose max-w-none">
                                <div
                                    dangerouslySetInnerHTML={{
                                        __html: previewContent.cleaned_markdown
                                            .replace(/\n/g, '<br>')
                                            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                                            .replace(/\*(.*?)\*/g, '<em>$1</em>')
                                    }}
                                />
                            </div>
                        </div>
                    </Modal>
                )}
            </div>
        </Layout>
    );
};

export default LessonContentDashboard;
