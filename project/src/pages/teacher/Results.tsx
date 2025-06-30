import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, BarChart3, Users, Clock, TrendingUp, Award, FileText, Target } from 'lucide-react';
import Layout from '../../components/layout/Layout';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import { API_ENDPOINTS } from '../../config/api';

const translations = {
  en: {
    back: "Back to Dashboard",
    assessmentResults: "Assessment Results",
    detailedReport: "Detailed Report",
    completionRate: "Completion Rate",
    averageScore: "Average Score",
    passRate: "Pass Rate",
    avgTime: "Avg Time",
    aiAnalytics: "🤖 AI Analytics & Insights",
    generateAI: "Generate AI Insights",
    generating: "Generating...",
    clickGenerate: 'Click "Generate AI Insights" to get detailed analytics powered by AI',
    getPersonalized: "Get personalized recommendations and visualizations for this assessment",
    performanceAnalysis: "Performance Analysis",
    scoreDistribution: "Score Distribution",
    strengths: "✅ Strengths",
    weaknesses: "⚠️ Areas for Improvement",
    recommendations: "📋 Recommendations",
    timeInsights: "⏱️ Time Management Insights",
    assessmentImprovements: "🎯 Assessment Improvement Suggestions",
    generatedOn: "Generated on",
    performanceByDifficulty: "Performance by Difficulty",
    performanceByBloom: "Performance by Bloom Level",
    questionPerformance: "Question Performance",
    correct: "correct",
    totalResponses: "total responses",
    classAverageProgress: "Class Average Score Progress",
    passRateProgress: "Pass Rate Progress",
    individualPerformance: "Individual Student Performance",
    student: "Student",
    score: "Score",
    questionsCorrect: "Questions Correct",
    timeTaken: "Time Taken",
    completedAt: "Completed At",
    statisticsGenerated: "Statistics generated on",
    noResults: "No Results Available",
    noStudents: "No students have completed this assessment yet. Results will appear here once students start submitting their responses.",
    returnDashboard: "Return to Dashboard",
    assessmentNotFound: "Assessment results not found",
    switchToHindi: "Switch to Hindi",
    switchToEnglish: "Switch to English",
    loading: "Loading assessment results..."
  },
  hi: {
    back: "डैशबोर्ड पर वापस जाएं",
    assessmentResults: "मूल्यांकन परिणाम",
    detailedReport: "विस्तृत रिपोर्ट",
    completionRate: "पूर्णता दर",
    averageScore: "औसत स्कोर",
    passRate: "उत्तीर्ण दर",
    avgTime: "औसत समय",
    aiAnalytics: "🤖 एआई एनालिटिक्स और इनसाइट्स",
    generateAI: "एआई इनसाइट्स प्राप्त करें",
    generating: "प्राप्त किया जा रहा है...",
    clickGenerate: '"एआई इनसाइट्स प्राप्त करें" पर क्लिक करें विस्तृत एनालिटिक्स के लिए',
    getPersonalized: "इस मूल्यांकन के लिए व्यक्तिगत अनुशंसाएँ और विज़ुअलाइज़ेशन प्राप्त करें",
    performanceAnalysis: "प्रदर्शन विश्लेषण",
    scoreDistribution: "स्कोर वितरण",
    strengths: "✅ ताकत",
    weaknesses: "⚠️ सुधार के क्षेत्र",
    recommendations: "📋 अनुशंसाएँ",
    timeInsights: "⏱️ समय प्रबंधन इनसाइट्स",
    assessmentImprovements: "🎯 मूल्यांकन सुधार सुझाव",
    generatedOn: "निर्मित तिथि",
    performanceByDifficulty: "कठिनाई के अनुसार प्रदर्शन",
    performanceByBloom: "ब्लूम स्तर के अनुसार प्रदर्शन",
    questionPerformance: "प्रश्न प्रदर्शन",
    correct: "सही",
    totalResponses: "कुल उत्तर",
    classAverageProgress: "कक्षा औसत स्कोर प्रगति",
    passRateProgress: "उत्तीर्ण दर प्रगति",
    individualPerformance: "व्यक्तिगत छात्र प्रदर्शन",
    student: "छात्र",
    score: "स्कोर",
    questionsCorrect: "सही प्रश्न",
    timeTaken: "लिया गया समय",
    completedAt: "पूर्ण हुआ",
    statisticsGenerated: "आँकड़े निर्मित तिथि",
    noResults: "कोई परिणाम उपलब्ध नहीं",
    noStudents: "अभी तक किसी छात्र ने यह मूल्यांकन पूरा नहीं किया है। जैसे ही छात्र अपने उत्तर जमा करेंगे, परिणाम यहाँ दिखाई देंगे।",
    returnDashboard: "डैशबोर्ड पर लौटें",
    assessmentNotFound: "मूल्यांकन परिणाम नहीं मिले",
    switchToHindi: "हिंदी में बदलें",
    switchToEnglish: "अंग्रेज़ी में बदलें",
    loading: "मूल्यांकन परिणाम लोड हो रहे हैं..."
  }
};



interface AssessmentStatistics {
  assessment_id: number;
  assessment_title: string;
  statistics: {
    total_students: number;
    completed_students: number;
    average_score: number;
    pass_rate: number;
    average_time_seconds: number;
    difficulty_breakdown: { [key: string]: any };
    bloom_level_breakdown: { [key: string]: any };
    question_performance: { [key: string]: any };
    generated_at: string;
  } | null;
}

interface StudentPerformance {
  student_id: number;
  student_name?: string;
  score: number;
  completion_time: number;
  attempt_date: string;
  questions_correct: number;
  total_questions: number;
}

interface ClassProgress {
  assessment_id: number;
  assessment_title: string;
  completion_date: string;
  class_average: number;
  pass_rate: number;
  total_participants: number;
}

interface AIAnalytics {
  assessment_id: number;
  raw_analytics: any;
  ai_insights: {
    performance_analysis: string;
    strengths: string[];
    weaknesses: string[];
    recommendations: string[];
    ascii_visualization: string;
    time_insights: string;
    assessment_improvements: string[];
  };
  generated_at: string;
}

const Results: React.FC = () => {
  const navigate = useNavigate();
  const { assessmentId } = useParams<{ assessmentId: string }>();
  const [statistics, setStatistics] = useState<AssessmentStatistics | null>(null);
  const [studentPerformances, setStudentPerformances] = useState<StudentPerformance[]>([]);
  const [classProgress, setClassProgress] = useState<ClassProgress[]>([]);
  const [aiAnalytics, setAiAnalytics] = useState<AIAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [error, setError] = useState<string>('');
  const [lang, setLang] = useState<'en' | 'hi'>('en');
  const t = translations[lang];

  useEffect(() => {
    const fetchStatistics = async () => {
      if (!assessmentId) {
        setError('Assessment ID not provided');
        setLoading(false);
        return;
      }

      try {
        // Fetch individual assessment statistics
        const response = await fetch(API_ENDPOINTS.assessmentStatistics(parseInt(assessmentId)));
        if (response.ok) {
          const data = await response.json();
          setStatistics(data);
        } else {
          setError('Failed to fetch assessment statistics');
        }

        // Fetch all assessments for class progress visualization
        const assessmentsResponse = await fetch(API_ENDPOINTS.assessments);
        if (assessmentsResponse.ok) {
          const assessments = await assessmentsResponse.json();
          const progressData: ClassProgress[] = [];

          for (const assessment of assessments) {
            try {
              const statResponse = await fetch(API_ENDPOINTS.assessmentStatistics(assessment.id));
              if (statResponse.ok) {
                const statData = await statResponse.json();
                if (statData.statistics) {
                  progressData.push({
                    assessment_id: assessment.id,
                    assessment_title: assessment.topic,
                    completion_date: assessment.created_at,
                    class_average: statData.statistics.average_score,
                    pass_rate: statData.statistics.pass_rate,
                    total_participants: statData.statistics.completed_students
                  });
                }
              }
            } catch (error) {
              console.warn(`Failed to fetch progress for assessment ${assessment.id}`);
            }
          }

          // Sort by creation date
          progressData.sort((a, b) => new Date(a.completion_date).getTime() - new Date(b.completion_date).getTime());
          setClassProgress(progressData);
        }

        // Mock student performance data for individual assessment
        const mockStudentPerformances: StudentPerformance[] = [
          { student_id: 1, student_name: 'Student 1', score: 85, completion_time: 1200, attempt_date: '2025-06-19T10:00:00Z', questions_correct: 4, total_questions: 5 },
          { student_id: 2, student_name: 'Student 2', score: 60, completion_time: 1800, attempt_date: '2025-06-19T11:00:00Z', questions_correct: 3, total_questions: 5 },
          { student_id: 3, student_name: 'Student 3', score: 95, completion_time: 900, attempt_date: '2025-06-19T12:00:00Z', questions_correct: 5, total_questions: 5 },
        ];
        setStudentPerformances(mockStudentPerformances);

      } catch (error) {
        console.error('Error fetching statistics:', error);
        setError('Error loading statistics');
      } finally {
        setLoading(false);
      }
    };

    fetchStatistics();
  }, [assessmentId]);

  const generateAIAnalytics = async () => {
    if (!assessmentId) return;

    setAnalyticsLoading(true);
    try {
      const response = await fetch(API_ENDPOINTS.assessmentAnalytics(parseInt(assessmentId)));
      if (response.ok) {
        const analyticsData = await response.json();
        setAiAnalytics(analyticsData);
      } else {
        console.error('Failed to generate AI analytics');
      }
    } catch (error) {
      console.error('Error generating AI analytics:', error);
    } finally {
      setAnalyticsLoading(false);
    }
  };

  const formatTime = (seconds: number): string => {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.floor(seconds % 60);
    return `${minutes}m ${remainingSeconds}s`;
  };

  const formatDateTime = (dateString: string): string => {
    return new Date(dateString).toLocaleString();
  };

  if (loading) {
    return (
      <Layout>
        <div className="flex items-center justify-center min-h-96">
          <div className="text-lg">{t.loading}</div>
        </div>
      </Layout>
    );
  }

  if (error || !statistics) {
    return (
      <Layout>
        <div className="max-w-6xl mx-auto">
          <Button
            onClick={() => navigate('/teacher')}
            className="mb-6 flex items-center gap-2"
            variant="outline"
          >
            <ArrowLeft className="w-4 h-4" />
            {t.back}
          </Button>
          <Card className="p-8 text-center">
            <div className="text-red-600 text-lg mb-4">
              {error || t.assessmentNotFound}
            </div>
            <Button onClick={() => navigate('/teacher')}>
              {t.returnDashboard}
            </Button>
          </Card>
        </div>
      </Layout>
    );
  }

  const stats = statistics.statistics;

  return (
    <Layout>
      <div className="max-w-6xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <Button
              variant="outline"
              onClick={() => navigate('/teacher')}
              icon={ArrowLeft}
            >
              {t.back}
            </Button>
                <div>
                  <h1 className="text-2xl font-bold text-gray-900">{t.assessmentResults}</h1>
                  <p className="text-gray-600">{statistics.assessment_title}</p>
                </div>
          </div>
          <Button
            onClick={() => navigate(`/teacher/assessment/${assessmentId}/report`)}
            icon={FileText}
            variant="outline"
          >
            {t.detailedReport}
          </Button>

          <button
            className="px-4 py-2 rounded bg-gray-200 hover:bg-gray-300 text-sm"
            onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}
          >
            {lang === 'en' ? t.switchToHindi : t.switchToEnglish}
          </button>
        </div>

        {/* Statistics Overview */}
        {stats ? (
          <>
            {/* Key Metrics */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <Card className="p-6">
                <div className="flex items-center">
                  <div className="p-3 rounded-lg bg-blue-100 text-blue-600">
                    <Users className="w-6 h-6" />
                  </div>
                  <div className="ml-4">
                    <p className="text-sm font-medium text-gray-600">{t.completionRate}</p>
                    <p className="text-2xl font-bold text-gray-900">
                      {stats.total_students > 0 ? Math.round((stats.completed_students / stats.total_students) * 100) : 0}%
                    </p>
                    <p className="text-sm text-gray-500">
                      {stats.completed_students} of {stats.total_students} students
                    </p>
                  </div>
                </div>
              </Card>

              <Card className="p-6">
                <div className="flex items-center">
                  <div className="p-3 rounded-lg bg-green-100 text-green-600">
                    <Target className="w-6 h-6" />
                  </div>
                  <div className="ml-4">
                    <p className="text-sm font-medium text-gray-600">{t.averageScore}</p>
                    <p className="text-2xl font-bold text-gray-900">{Math.round(stats.average_score)}%</p>
                  </div>
                </div>
              </Card>

              <Card className="p-6">
                <div className="flex items-center">
                  <div className="p-3 rounded-lg bg-purple-100 text-purple-600">
                    <TrendingUp className="w-6 h-6" />
                  </div>
                  <div className="ml-4">
                    <p className="text-sm font-medium text-gray-600">{t.passRate}</p>
                    <p className="text-2xl font-bold text-gray-900">{Math.round(stats.pass_rate)}%</p>
                  </div>
                </div>
              </Card>

              <Card className="p-6">
                <div className="flex items-center">
                  <div className="p-3 rounded-lg bg-orange-100 text-orange-600">
                    <Clock className="w-6 h-6" />
                  </div>
                  <div className="ml-4">
                    <p className="text-sm font-medium text-gray-600">{t.avgTime}</p>
                    <p className="text-2xl font-bold text-gray-900">
                      {formatTime(stats.average_time_seconds)}
                    </p>
                  </div>
                </div>
              </Card>
            </div>

            {/* AI Analytics Section */}
            <Card className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
                  {t.aiAnalytics}
                </h3>
                <Button
                  onClick={generateAIAnalytics}
                  disabled={analyticsLoading}
                  variant="outline"
                  size="sm"
                >
                  {analyticsLoading ? t.generating : t.generateAI}
                </Button>
              </div>

              {aiAnalytics ? (
                <div className="space-y-6">
                  {/* Performance Analysis */}
                  <div>
                    <h4 className="font-medium text-gray-900 mb-2">{t.performanceAnalysis}</h4>
                    <p className="text-gray-600 text-sm leading-relaxed">
                      {aiAnalytics.ai_insights.performance_analysis}
                    </p>
                  </div>

                  {/* Score Distribution Visualization */}
                  <div>
                    <h4 className="font-medium text-gray-900 mb-2">{t.scoreDistribution}</h4>
                    <pre className="bg-gray-50 p-4 rounded-lg text-sm font-mono whitespace-pre-wrap">
                      {aiAnalytics.ai_insights.ascii_visualization}
                    </pre>
                  </div>

                  {/* Strengths and Weaknesses */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                      <h4 className="font-medium text-gray-900 mb-2 text-green-700">{t.strengths}</h4>
                      <ul className="space-y-1">
                        {aiAnalytics.ai_insights.strengths.map((strength, index) => (
                          <li key={index} className="text-sm text-gray-600 flex items-start gap-2">
                            <span className="text-green-500 mt-0.5">•</span>
                            {strength}
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div>
                      <h4 className="font-medium text-gray-900 mb-2 text-red-700">{t.weaknesses}</h4>
                      <ul className="space-y-1">
                        {aiAnalytics.ai_insights.weaknesses.map((weakness, index) => (
                          <li key={index} className="text-sm text-gray-600 flex items-start gap-2">
                            <span className="text-red-500 mt-0.5">•</span>
                            {weakness}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  {/* Recommendations */}
                  <div>
                    <h4 className="font-medium text-gray-900 mb-2">📋 {t.recommendations}</h4>
                    <ul className="space-y-2">
                      {aiAnalytics.ai_insights.recommendations.map((recommendation, index) => (
                        <li key={index} className="text-sm text-gray-600 flex items-start gap-2">
                          <span className="text-blue-500 mt-0.5 font-bold">→</span>
                          {recommendation}
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* Time Analysis */}
                  <div>
                    <h4 className="font-medium text-gray-900 mb-2">{t.timeInsights}</h4>
                    <p className="text-gray-600 text-sm leading-relaxed">
                      {aiAnalytics.ai_insights.time_insights}
                    </p>
                  </div>

                  {/* Assessment Improvements */}
                  <div>
                    <h4 className="font-medium text-gray-900 mb-2">{t.assessmentImprovements}</h4>
                    <ul className="space-y-2">
                      {aiAnalytics.ai_insights.assessment_improvements.map((improvement, index) => (
                        <li key={index} className="text-sm text-gray-600 flex items-start gap-2">
                          <span className="text-purple-500 mt-0.5 font-bold">▶</span>
                          {improvement}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="text-xs text-gray-400 pt-2 border-t">
                    {t.generatedOn}: {new Date(aiAnalytics.generated_at).toLocaleString()}
                  </div>
                </div>
              ) : (
                <div className="text-center py-8 text-gray-500">
                  <p className="mb-2">{t.clickGenerate}</p>
                  <p className="text-sm">{t.getPersonalized}</p>
                </div>
              )}
            </Card>

            {/* Performance Breakdown */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Difficulty Breakdown */}
              <Card className="p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                  <BarChart3 className="w-5 h-5 text-purple-600" />
                  {t.performanceByDifficulty}
                </h3>
                <div className="space-y-3">
                  {Object.entries(stats.difficulty_breakdown || {}).map(([difficulty, data]: [string, any]) => (
                    <div key={difficulty} className="flex items-center justify-between">
                      <span className="text-sm font-medium text-gray-700 capitalize">{difficulty}</span>
                      <div className="flex items-center gap-2">
                        <div className="w-32 bg-gray-200 rounded-full h-2">
                          <div
                            className="bg-purple-600 h-2 rounded-full"
                            style={{ width: `${data.accuracy || 0}%` }}
                          ></div>
                        </div>
                        <span className="text-sm text-gray-600 w-12 text-right">
                          {Math.round(data.accuracy || 0)}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              {/* Bloom Level Breakdown */}
              <Card className="p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                  <Target className="w-5 h-5 text-blue-600" />
                  {t.performanceByBloom}
                </h3>
                <div className="space-y-3">
                  {Object.entries(stats.bloom_level_breakdown || {}).map(([level, data]: [string, any]) => (
                    <div key={level} className="flex items-center justify-between">
                      <span className="text-sm font-medium text-gray-700 capitalize">{level}</span>
                      <div className="flex items-center gap-2">
                        <div className="w-32 bg-gray-200 rounded-full h-2">
                          <div
                            className="bg-blue-600 h-2 rounded-full"
                            style={{ width: `${data.accuracy || 0}%` }}
                          ></div>
                        </div>
                        <span className="text-sm text-gray-600 w-12 text-right">
                          {Math.round(data.accuracy || 0)}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            </div>

            {/* Question Performance */}
            {stats.question_performance && Object.keys(stats.question_performance).length > 0 && (
              <Card className="p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">{t.questionPerformance}</h3>
                <div className="space-y-3">
                  {Object.entries(stats.question_performance).map(([questionId, data]: [string, any]) => (
                    <div key={questionId} className="p-4 bg-gray-50 rounded-lg">
                      <div className="flex justify-between items-start mb-2">
                        <span className="text-sm font-medium text-gray-700">Question {questionId}</span>
                        <span className="text-sm text-gray-600">
                          {Math.round(data.accuracy || 0)}% {t.correct}
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className={`h-2 rounded-full ${(data.accuracy || 0) >= 80 ? 'bg-green-600' :
                            (data.accuracy || 0) >= 60 ? 'bg-yellow-600' : 'bg-red-600'
                            }`}
                          style={{ width: `${data.accuracy || 0}%` }}
                        ></div>
                      </div>
                      <div className="flex justify-between text-xs text-gray-500 mt-1">
                        <span>{data.correct || 0} {t.correct}</span>
                        <span>{data.total || 0} {t.totalResponses}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            )}

            {/* Class Progress Over Time */}
            {classProgress.length > 0 && (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <Card>
                  <h3 className="text-lg font-medium text-gray-900 mb-4">{t.classAverageProgress}</h3>
                  <div className="space-y-2">
                    {classProgress.map(progress => (
                      <div key={progress.assessment_id} className="flex justify-between items-center p-2 bg-gray-50 rounded">
                        <span className="text-sm">{progress.assessment_title.substring(0, 20)}...</span>
                        <span className="font-medium">{progress.class_average.toFixed(1)}%</span>
                      </div>
                    ))}
                  </div>
                </Card>
                <Card>
                  <h3 className="text-lg font-medium text-gray-900 mb-4">{t.passRateProgress}</h3>
                  <div className="space-y-2">
                    {classProgress.map(progress => (
                      <div key={progress.assessment_id} className="flex justify-between items-center p-2 bg-gray-50 rounded">
                        <span className="text-sm">{progress.assessment_title.substring(0, 20)}...</span>
                        <span className="font-medium">{progress.pass_rate.toFixed(1)}%</span>
                      </div>
                    ))}
                  </div>
                </Card>
              </div>
            )}

            {/* Individual Student Performance */}
            {studentPerformances.length > 0 && (
              <Card className="p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                  <Award className="w-5 h-5 text-gold-600" />
                  {t.individualPerformance}
                </h3>
                <div className="overflow-x-auto">
                  <table className="w-full table-auto">
                    <thead>
                      <tr className="border-b border-gray-200">
                        <th className="text-left py-3 px-4 font-medium text-gray-700">{t.student}</th>
                        <th className="text-left py-3 px-4 font-medium text-gray-700">{t.score}</th>
                        <th className="text-left py-3 px-4 font-medium text-gray-700">{t.questionsCorrect}</th>
                        <th className="text-left py-3 px-4 font-medium text-gray-700">{t.timeTaken}</th>
                        <th className="text-left py-3 px-4 font-medium text-gray-700">{t.completedAt}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {studentPerformances.map((performance) => (
                        <tr key={performance.student_id} className="border-b border-gray-100 hover:bg-gray-50">
                          <td className="py-3 px-4">
                            {performance.student_name || `Student ${performance.student_id}`}
                          </td>
                          <td className="py-3 px-4">
                            <span className={`font-medium ${performance.score >= 80 ? 'text-green-600' :
                              performance.score >= 60 ? 'text-yellow-600' : 'text-red-600'
                              }`}>
                              {performance.score}%
                            </span>
                          </td>
                          <td className="py-3 px-4">
                            {performance.questions_correct}/{performance.total_questions}
                          </td>
                          <td className="py-3 px-4">
                            {formatTime(performance.completion_time)}
                          </td>
                          <td className="py-3 px-4 text-gray-600">
                            {new Date(performance.attempt_date).toLocaleDateString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            )}

            {/* Statistics Generation Info */}
            <Card className="p-4 bg-gray-50">
              <p className="text-sm text-gray-600 text-center">
               {t.statisticsGenerated} {formatDateTime(stats.generated_at)}
              </p>
            </Card>
          </>
        ) : (
          <Card className="p-8 text-center">
            <BarChart3 className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">{t.noResults}</h3>
            <p className="text-gray-600">
              {t.noStudents}
            </p>
          </Card>
        )}
      </div>
    </Layout>
  );
};

export default Results;
