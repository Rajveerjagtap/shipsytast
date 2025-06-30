import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { BookOpen, ChevronRight, Clock, Play } from 'lucide-react';
import Layout from '../../components/layout/Layout';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import { API_ENDPOINTS, Flashcard, FlashcardProgress } from '../../config/api';
import { CURRENT_STUDENT_ID } from '../../config/constants';

const translations = {
  en: {
    studyFirst: "Study First",
    learnConcepts: "Learn the concepts before taking the assessment",
    takeYourTime: "Take your time to understand",
    loading: "Loading study material...",
    noMaterial: "No study material available.",
    proceed: "Proceed to Assessment",
    skip: "Skip Study & Take Assessment",
    practice: "Practice with Examples",
    card: "Card",
    of: "of",
    exampleQuestion: "Example Question",
    backToKnowledge: "Back to Knowledge",
    submit: "Submit Answer",
    correct: "Correct!",
    incorrect: "Incorrect.",
    progress: "Progress",
    backToDashboard: "Back to Dashboard",
    errorLoading: "Failed to load study material. Please try again.",
    switchToHindi: "Switch to Hindi",
    switchToEnglish: "Switch to English",
    enterAnswer: "Enter your answer"
  },
  hi: {
    studyFirst: "पहले अध्ययन करें",
    learnConcepts: "मूल्यांकन देने से पहले अवधारणाएँ सीखें",
    takeYourTime: "समझने के लिए समय लें",
    loading: "अध्ययन सामग्री लोड हो रही है...",
    noMaterial: "कोई अध्ययन सामग्री उपलब्ध नहीं है।",
    proceed: "मूल्यांकन पर जाएं",
    skip: "अध्ययन छोड़ें और मूल्यांकन लें",
    practice: "उदाहरणों के साथ अभ्यास करें",
    card: "कार्ड",
    of: "में से",
    exampleQuestion: "उदाहरण प्रश्न",
    backToKnowledge: "ज्ञान पर वापस जाएं",
    submit: "उत्तर सबमिट करें",
    correct: "सही!",
    incorrect: "गलत।",
    progress: "प्रगति",
    backToDashboard: "डैशबोर्ड पर वापस जाएं",
    errorLoading: "अध्ययन सामग्री लोड करने में विफल। कृपया पुनः प्रयास करें।",
    switchToHindi: "हिंदी में बदलें",
    switchToEnglish: "अंग्रेज़ी में बदलें",
    enterAnswer: "अपना उत्तर दर्ज करें"
  }
};

const StudyFirst: React.FC = () => {
    const navigate = useNavigate();
    const { assessmentId } = useParams();

    const [flashcards, setFlashcards] = useState<Flashcard[]>([]);
    const [currentCardIndex, setCurrentCardIndex] = useState(0);
    const [currentMode, setCurrentMode] = useState<'knowledge' | 'questions'>('knowledge');
    const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
    const [userAnswers, setUserAnswers] = useState<{ [key: number]: string | string[] }>({});
    const [loading, setLoading] = useState(true);
    const [studyStartTime, setStudyStartTime] = useState(Date.now());
    const [error, setError] = useState<string>('');
    const [lang, setLang] = useState<'en' | 'hi'>('en');
    const t = translations[lang]; 

    // Fetch or create flashcards
    useEffect(() => {
        const initializeFlashcards = async () => {
            if (!assessmentId) return;

            try {
                setLoading(true);

                // First try to get existing flashcards
                let response = await fetch(API_ENDPOINTS.getFlashcards(Number(assessmentId)));
                let data = await response.json();

                // If no flashcards exist, create them
                if (!response.ok || !data.flashcards || data.flashcards.length === 0) {
                    console.log('No flashcards found, creating new ones...');

                    const createResponse = await fetch(API_ENDPOINTS.createFlashcards(Number(assessmentId)), {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                    });

                    if (createResponse.ok) {
                        const createData = await createResponse.json();
                        setFlashcards(createData.flashcards || []);
                    } else {
                        throw new Error('Failed to create flashcards');
                    }
                } else {
                    setFlashcards(data.flashcards || []);
                }

            } catch (error) {
                console.error('Error initializing flashcards:', error);
                setError('Failed to load study material. Please try again.');
            } finally {
                setLoading(false);
            }
        };

        initializeFlashcards();
    }, [assessmentId]);

    const currentCard = flashcards[currentCardIndex];
    const currentQuestion = currentCard?.example_questions[currentQuestionIndex];

    const updateProgress = async (progressData: Partial<FlashcardProgress>) => {
        if (!currentCard) return;

        try {
            await fetch(API_ENDPOINTS.updateFlashcardProgress(currentCard.id), {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    student_id: CURRENT_STUDENT_ID,
                    time_spent: progressData.total_time_seconds || 0,
                    ...progressData,
                }),
            });
        } catch (error) {
            console.error('Error updating progress:', error);
        }
    };

    const handleKnowledgeComplete = () => {
        const timeSpent = Math.round((Date.now() - studyStartTime) / 1000);

        updateProgress({
            knowledge_viewed: true,
            total_time_seconds: timeSpent,
        });

        setCurrentMode('questions');
        setCurrentQuestionIndex(0);
        setStudyStartTime(Date.now());
    };

    const handleAnswerChange = (value: string | string[]) => {
        if (!currentQuestion) return;

        setUserAnswers(prev => ({
            ...prev,
            [currentQuestionIndex]: value,
        }));
    };

    const handleQuestionSubmit = () => {
        if (!currentQuestion || !currentCard) return;

        const userAnswer = userAnswers[currentQuestionIndex];
        let isCorrect = false;

        // Check if answer is correct
        if (currentQuestion.type === 'mcq_single') {
            isCorrect = userAnswer === currentQuestion.correct_answer.answer;
        } else if (currentQuestion.type === 'mcq_multiple') {
            const userAnswerArray = Array.isArray(userAnswer) ? userAnswer : [userAnswer];
            const correctAnswers = currentQuestion.correct_answer.answers || [];
            isCorrect = userAnswerArray.length === correctAnswers.length &&
                userAnswerArray.every(ans => correctAnswers.includes(ans));
        } else if (currentQuestion.type === 'numeric') {
            const userValue = parseFloat(userAnswer as string);
            const correctValue = currentQuestion.correct_answer.value || 0;
            const tolerance = currentQuestion.correct_answer.tolerance || 0;
            isCorrect = Math.abs(userValue - correctValue) <= tolerance;
        }

        // Show feedback
        alert(isCorrect ?
            `Correct! ${currentQuestion.explanation}` :
            `Incorrect. ${currentQuestion.explanation}`
        );

        // Move to next question or card
        if (currentQuestionIndex < currentCard.example_questions.length - 1) {
            setCurrentQuestionIndex(currentQuestionIndex + 1);
        } else {
            // Completed this card
            const timeSpent = Math.round((Date.now() - studyStartTime) / 1000);

            updateProgress({
                examples_completed: currentCard.example_questions.length,
                total_time_seconds: timeSpent,
            });

            if (currentCardIndex < flashcards.length - 1) {
                // Move to next card
                setCurrentCardIndex(currentCardIndex + 1);
                setCurrentMode('knowledge');
                setCurrentQuestionIndex(0);
                setUserAnswers({});
                setStudyStartTime(Date.now());
            } else {
                // All cards completed, proceed to actual assessment
                navigate(`/student/assessment/${assessmentId}/take`);
            }
        }
    };

    const handleSkipStudy = () => {
        navigate(`/student/assessment/${assessmentId}/take`);
    };

    if (loading) {
        return (
            <Layout>
                <div className="flex justify-center items-center min-h-64">
                    <div className="text-center">
                        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto mb-4"></div>
                        <p className="text-gray-600">{t.loading}</p>
                    </div>
                </div>
            </Layout>
        );
    }

    if (error) {
        return (
            <Layout>
                <Card className="max-w-md mx-auto text-center">
                    <p className="text-red-600 mb-4">{error}</p>
                    <Button onClick={() => navigate('/student')} variant="outline">
                        {t.backToDashboard}
                    </Button>
                </Card>
            </Layout>
        );
    }

    if (!currentCard) {
        return (
            <Layout>
                <Card className="max-w-md mx-auto text-center">
                    <p className="text-gray-600 mb-4">{t.noMaterial}</p>
                    <Button onClick={handleSkipStudy}>
                        {t.proceed}
                        </Button>
                </Card>
            </Layout>
        );
    }

    const renderKnowledgeMode = () => (
        <Card className="max-w-4xl mx-auto">
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center space-x-3">
                    <BookOpen className="w-6 h-6 text-primary-600" />
                    <h2 className="text-xl font-semibold text-gray-900">{currentCard.title}</h2>
                </div>
                <div className="text-sm text-gray-500">
                {t.card} {currentCardIndex + 1} {t.of} {flashcards.length}
                </div>
            </div>

            <div className="prose max-w-none mb-8">
                <div className="text-gray-700 leading-relaxed whitespace-pre-line">
                    {currentCard.knowledge_content}
                </div>
            </div>

            <div className="flex justify-between">
                <Button onClick={handleSkipStudy} variant="outline">
                 {t.skip}
                </Button>
                <Button onClick={handleKnowledgeComplete} icon={ChevronRight}>
                 {t.practice}
                </Button>
            </div>
        </Card>
    );

    const renderQuestionMode = () => (
        <Card className="max-w-4xl mx-auto">
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center space-x-3">
                    <Play className="w-6 h-6 text-secondary-600" />
                    <h2 className="text-xl font-semibold text-gray-900">
                    {t.exampleQuestion} {currentQuestionIndex + 1} {t.of} {currentCard.example_questions.length}</h2>
                </div>
                <div className="text-sm text-gray-500">
                {t.card} {currentCardIndex + 1} {t.of} {flashcards.length}
                </div>
            </div>

            <div className="mb-6">
                <h3 className="text-lg font-medium text-gray-900 mb-4">
                    {currentQuestion.question}
                </h3>

                {currentQuestion.type === 'mcq_single' && currentQuestion.options && (
                    <div className="space-y-2">
                        {Object.entries(currentQuestion.options).map(([key, value]) => (
                            <label key={key} className="flex items-center space-x-3 p-3 rounded-lg border hover:bg-gray-50 cursor-pointer">
                                <input
                                    type="radio"
                                    name="answer"
                                    value={key}
                                    checked={userAnswers[currentQuestionIndex] === key}
                                    onChange={(e) => handleAnswerChange(e.target.value)}
                                    className="w-4 h-4 text-primary-600"
                                />
                                <span>{key}. {value}</span>
                            </label>
                        ))}
                    </div>
                )}

                {currentQuestion.type === 'mcq_multiple' && currentQuestion.options && (
                    <div className="space-y-2">
                        {Object.entries(currentQuestion.options).map(([key, value]) => (
                            <label key={key} className="flex items-center space-x-3 p-3 rounded-lg border hover:bg-gray-50 cursor-pointer">
                                <input
                                    type="checkbox"
                                    value={key}
                                    checked={Array.isArray(userAnswers[currentQuestionIndex]) &&
                                        (userAnswers[currentQuestionIndex] as string[]).includes(key)}
                                    onChange={(e) => {
                                        const currentAnswers = (userAnswers[currentQuestionIndex] as string[]) || [];
                                        if (e.target.checked) {
                                            handleAnswerChange([...currentAnswers, key]);
                                        } else {
                                            handleAnswerChange(currentAnswers.filter(ans => ans !== key));
                                        }
                                    }}
                                    className="w-4 h-4 text-primary-600"
                                />
                                <span>{key}. {value}</span>
                            </label>
                        ))}
                    </div>
                )}

                {currentQuestion.type === 'numeric' && (
                    <input
                    type="number"
                    value={userAnswers[currentQuestionIndex] as string || ''}
                    onChange={(e) => handleAnswerChange(e.target.value)}
                    placeholder={t.enterAnswer}
                    className="w-full p-3 border rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
/>
                )}
            </div>

            <div className="flex justify-between">
                <Button
                    onClick={() => setCurrentMode('knowledge')}
                    variant="outline">{t.backToKnowledge}
                </Button>
                <Button
                onClick={handleQuestionSubmit}
                disabled={!userAnswers[currentQuestionIndex]}
                >{t.submit} </Button>
            </div>
        </Card>
    );

    return (
        <Layout>
            <div className="mb-6">
                <div className="flex items-center justify-between">
                    <div>
                        <h1 className="text-2xl font-bold text-gray-900">{t.studyFirst}</h1>
                        <p className="text-gray-600">{t.learnConcepts}</p>
                    </div>
                    <button
                    className="mt-4 px-4 py-2 rounded bg-gray-200 hover:bg-gray-300 text-sm"
                    onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}>
                     {lang === 'en' ? t.switchToHindi : t.switchToEnglish}
                    </button>
                    <div className="flex items-center space-x-2 text-sm text-gray-500">
                        <Clock className="w-4 h-4" />
                        <span>{t.takeYourTime}</span>
                    </div>
                </div>

                {/* Progress indicator */}
                <div className="mt-4">
                    <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                            className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                            style={{
                                width: `${((currentCardIndex + (currentMode === 'questions' ? 0.5 : 0)) / flashcards.length) * 100}%`
                            }}
                        ></div>
                    </div>
                    <p className="text-xs text-gray-500 mt-1">
                    {t.progress}: {Math.round(((currentCardIndex + (currentMode === 'questions' ? 0.5 : 0)) / flashcards.length) * 100)}%</p>
                </div>
            </div>

            {currentMode === 'knowledge' ? renderKnowledgeMode() : renderQuestionMode()}
        </Layout>
    );
};

export default StudyFirst;
