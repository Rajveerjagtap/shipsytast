import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, BookOpen, Users, BarChart3, Eye, Trash2 } from 'lucide-react';
import Layout from '../../components/layout/Layout';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import Modal from '../../components/ui/Modal';
import { API_ENDPOINTS, AssignmentSettings } from '../../config/api';

// Translations for English and Hindi
const translations = {
  en: {
    dashboard: "Teacher Dashboard",
    welcome: "Welcome back! Manage your assessments and track student progress.",
    viewAnalytics: "View Analytics",
    createAssessment: "Create Assessment",
    totalAssessments: "Total Assessments",
    studentsEnrolled: "Students Enrolled",
    avgScore: "Avg. Score",
    classPerformance: "Class Performance Overview",
    assessmentsCompleted: "Assessments Completed:",
    averageScore: "Average Score:",
    passRate: "Pass Rate:",
    studentsEnrolledLabel: "Students Enrolled:",
    yourAssessments: "Your Assessments",
    noAssessments: "No Assessments Yet",
    createFirst: "Create your first assessment to get started",
    bloomLevel: "Bloom Level:",
    questions: "Questions:",
    created: "Created:",
    maxAttempts: "Max Attempts:",
    unlimited: "Unlimited",
    published: "Published",
    performanceOverview: "Class Performance Overview",
    completed: "Assessments Completed:",
    avgScoreShort: "Average Score:",
    passRateShort: "Pass Rate:",
    students: "Students Enrolled:",
    dueDate: "Due Date:",
    view: "View",
    analytics: "Analytics",
    delete: "Delete",
    deleteAssessment: "Delete Assessment",
    deleteConfirm: "Are you sure you want to delete this assessment?",
    deleteWarning: "This will permanently delete",
    andAllData: "and all associated data including student responses and statistics.",
    cancel: "Cancel",
    deleteBtn: "Delete Assessment",
    loading: "Loading dashboard...",
    switchToHindi: "Switch to Hindi",
    switchToEnglish: "Switch to English",
    expired: "Expired",
    active: "Active",
    open: "Open",
    noSettings: "No Settings",
    manageLessons: "Manage Lesson Content",
    lessonContentDesc: "Upload and manage lesson content from NCERT PDFs"
  },
  hi: {
    dashboard: "शिक्षक डैशबोर्ड",
    welcome: "वापसी पर स्वागत है! अपने मूल्यांकन प्रबंधित करें और छात्रों की प्रगति ट्रैक करें।",
    viewAnalytics: "एनालिटिक्स देखें",
    createAssessment: "मूल्यांकन बनाएं",
    totalAssessments: "कुल मूल्यांकन",
    studentsEnrolled: "नामांकित छात्र",
    avgScore: "औसत स्कोर",
    classPerformance: "कक्षा प्रदर्शन अवलोकन",
    assessmentsCompleted: "पूर्ण किए गए मूल्यांकन:",
    averageScore: "औसत स्कोर:",
    passRate: "उत्तीर्ण दर:",
    studentsEnrolledLabel: "नामांकित छात्र:",
    yourAssessments: "आपके मूल्यांकन",
    noAssessments: "अभी तक कोई मूल्यांकन नहीं",
    createFirst: "शुरू करने के लिए अपना पहला मूल्यांकन बनाएं",
    bloomLevel: "ब्लूम स्तर:",
    questions: "प्रश्न:",
    created: "निर्मित:",
    maxAttempts: "अधिकतम प्रयास:",
    unlimited: "असीमित",
    published: "प्रकाशित",
    performanceOverview: "कक्षा प्रदर्शन अवलोकन",
    completed: "पूर्ण किए गए मूल्यांकन:",
    avgScoreShort: "औसत स्कोर:",
    passRateShort: "उत्तीर्ण दर:",
    students: "नामांकित छात्र:",
    dueDate: "समाप्ति तिथि:",
    view: "देखें",
    analytics: "एनालिटिक्स",
    delete: "हटाएं",
    deleteAssessment: "मूल्यांकन हटाएं",
    deleteConfirm: "क्या आप वाकई इस मूल्यांकन को हटाना चाहते हैं?",
    deleteWarning: "यह स्थायी रूप से हट जाएगा",
    andAllData: "और सभी संबंधित डेटा सहित छात्र प्रतिक्रियाएँ और आँकड़े।",
    cancel: "रद्द करें",
    deleteBtn: "मूल्यांकन हटाएं",
    loading: "डैशबोर्ड लोड हो रहा है...",
    switchToHindi: "हिंदी में बदलें",
    switchToEnglish: "अंग्रेज़ी में बदलें",
    expired: "समाप्त",
    active: "सक्रिय",
    open: "खुला",
    noSettings: "कोई सेटिंग नहीं",
    manageLessons: "पाठ सामग्री प्रबंधन",
    lessonContentDesc: "NCERT PDF से पाठ सामग्री अपलोड और प्रबंधित करें"
  }
};

interface Assessment {
  id: number;
  topic: string;
  description: string;
  bloom_level: string;
  created_at: string;
  questions_count: number;
  assignment_settings?: AssignmentSettings | null;
}

interface AssessmentStatistics {
  total_students: number;
  completed_students: number;
  average_score: number;
  pass_rate: number;
  average_time_seconds: number;
}

interface ClassStatistics {
  total_assessments: number;
  total_students_enrolled: number;
  total_assessments_completed: number;
  overall_average_score: number;
  overall_pass_rate: number;
}

const TeacherDashboard: React.FC = () => {
  const navigate = useNavigate();
  const [assessments, setAssessments] = useState<Assessment[]>([]);
  const [classStats, setClassStats] = useState<ClassStatistics | null>(null);
  const [assessmentStats, setAssessmentStats] = useState<{ [key: number]: AssessmentStatistics }>({});
  const [loading, setLoading] = useState(true);
  const [deleteModal, setDeleteModal] = useState<{ show: boolean; assessment: Assessment | null }>({
    show: false,
    assessment: null
  });
  const [deleting, setDeleting] = useState(false);
  const [lang, setLang] = useState<'en' | 'hi'>('en');
  const t = translations[lang];

  // Fetch assessments and class statistics
  useEffect(() => {
    const fetchData = async () => {
      try {
        const assessmentsResponse = await fetch(API_ENDPOINTS.assessments);
        if (assessmentsResponse.ok) {
          const assessmentsData = await assessmentsResponse.json();
          const sortedAssessments = assessmentsData.sort((a: Assessment, b: Assessment) =>
            new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
          );
          setAssessments(sortedAssessments);

          const statsData: { [key: number]: AssessmentStatistics } = {};
          for (const assessment of sortedAssessments) {
            try {
              const statResponse = await fetch(API_ENDPOINTS.assessmentStatistics(assessment.id));
              if (statResponse.ok) {
                const statData = await statResponse.json();
                if (statData.statistics) {
                  statsData[assessment.id] = statData.statistics;
                }
              }
            } catch (error) {
              console.warn(`Failed to fetch stats for assessment ${assessment.id}:`, error);
            }
          }
          setAssessmentStats(statsData);
        }

        const statsResponse = await fetch(API_ENDPOINTS.classStatistics);
        if (statsResponse.ok) {
          const statsData = await statsResponse.json();
          setClassStats(statsData);
        }
      } catch (error) {
        console.error('Error fetching data:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  const handleDeleteAssessment = async () => {
    if (!deleteModal.assessment) return;

    setDeleting(true);
    try {
      const response = await fetch(API_ENDPOINTS.deleteAssessment(deleteModal.assessment.id), {
        method: 'DELETE',
      });

      if (response.ok) {
        setAssessments(prev => prev.filter(a => a.id !== deleteModal.assessment!.id));
        setDeleteModal({ show: false, assessment: null });
      } else {
        console.error('Failed to delete assessment');
      }
    } catch (error) {
      console.error('Error deleting assessment:', error);
    } finally {
      setDeleting(false);
    }
  };

  const stats = [
    {
      label: t.totalAssessments,
      value: classStats?.total_assessments || assessments.length,
      icon: BookOpen,
      color: 'primary'
    },
    {
      label: t.studentsEnrolled,
      value: classStats?.total_students_enrolled || 0,
      icon: Users,
      color: 'secondary'
    },
    {
      label: t.avgScore,
      value: classStats?.overall_average_score ? `${classStats.overall_average_score.toFixed(1)}%` : '0%',
      icon: BarChart3,
      color: 'success'
    },
  ];

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString();
  };

  const formatTime = (seconds: number): string => {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.floor(seconds % 60);
    return `${minutes}m ${remainingSeconds}s`;
  };

  const capitalizeFirst = (str: string) => {
    return str.charAt(0).toUpperCase() + str.slice(1).toLowerCase();
  };

  const getAssignmentStatusInfo = (assessment: Assessment) => {
    if (!assessment.assignment_settings) {
      return { status: t.noSettings, color: 'gray-500' };
    }

    const settings = assessment.assignment_settings;
    const now = new Date();
    const dueDate = settings.due_date ? new Date(settings.due_date) : null;

    if (dueDate && now > dueDate) {
      return { status: t.expired, color: 'red-500' };
    } else if (dueDate) {
      return { status: t.active, color: 'green-500' };
    } else {
      return { status: t.open, color: 'blue-500' };
    }
  };

  if (loading) {
    return (
      <Layout>
        <div className="flex items-center justify-center h-64">
          <div className="text-lg text-gray-600">{t.loading}</div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="space-y-8">
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{t.dashboard}</h1>
            <p className="text-gray-600">{t.welcome}</p>
          </div>
          <div className="flex space-x-3">
            <Button
              variant="outline"
              onClick={() => navigate('/teacher/results')}
              icon={BarChart3}
            >
              {t.viewAnalytics}
            </Button>
            <Button
              variant="outline"
              onClick={() => navigate('/teacher/lesson-content')}
              icon={BookOpen}
            >
              {t.manageLessons}
            </Button>
            <Button
              onClick={() => navigate('/teacher/create-assessment')}
              icon={Plus}
            >
              {t.createAssessment}
            </Button>
            <button
              className="ml-2 px-4 py-2 rounded bg-gray-200 hover:bg-gray-300 text-sm"
              onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}
            >
              {lang === 'en' ? t.switchToHindi : t.switchToEnglish}
            </button>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {stats.map((stat, index) => (
            <Card key={index} className="text-center">
              <div className="flex items-center justify-center w-12 h-12 mx-auto mb-4 bg-primary-100 rounded-xl">
                <stat.icon className="w-6 h-6 text-primary-600" />
              </div>
              <h3 className="text-2xl font-bold text-gray-900">{stat.value}</h3>
              <p className="text-gray-600">{stat.label}</p>
            </Card>
          ))}
        </div>

        {/* Class Statistics Summary */}
        {classStats && classStats.total_assessments_completed > 0 && (
          <Card className="p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">{t.classPerformance}</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <span className="text-gray-600">{t.assessmentsCompleted}</span>
                <div className="text-lg font-semibold">{classStats.total_assessments_completed}</div>
              </div>
              <div>
                <span className="text-gray-600">{t.averageScore}</span>
                <div className="text-lg font-semibold">{classStats.overall_average_score.toFixed(1)}%</div>
              </div>
              <div>
                <span className="text-gray-600">{t.passRate}</span>
                <div className="text-lg font-semibold">{classStats.overall_pass_rate.toFixed(1)}%</div>
              </div>
              <div>
                <span className="text-gray-600">{t.studentsEnrolledLabel}</span>
                <div className="text-lg font-semibold">{classStats.total_students_enrolled}</div>
              </div>
            </div>
          </Card>
        )}

        {/* Assessments Section */}
        <div>
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-semibold text-gray-900">{t.yourAssessments}</h2>
          </div>

          <div className="grid gap-6">
            {assessments.length === 0 ? (
              <Card className="p-8 text-center">
                <BookOpen className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                <h3 className="text-lg font-medium text-gray-900 mb-2">{t.noAssessments}</h3>
                <p className="text-gray-600 mb-4">{t.createFirst}</p>
                <Button onClick={() => navigate('/teacher/create-assessment')} icon={Plus}>
                  {t.createAssessment}
                </Button>
              </Card>
            ) : (
              assessments.map((assessment) => {
                const statusInfo = getAssignmentStatusInfo(assessment);
                return (
                  <Card key={assessment.id} hover className="p-6">
                    <div className="flex justify-between items-start">
                      <div className="flex-1">
                        <div className="flex items-center justify-between mb-2">
                          <h3 className="text-lg font-semibold text-gray-900">{assessment.topic}</h3>
                          <div className="flex items-center space-x-2">
                            <span className={`px-2 py-1 text-xs font-medium rounded-full text-${statusInfo.color}`}>
                              {statusInfo.status}
                            </span>
                            <span className="px-2 py-1 text-xs font-medium rounded-full bg-primary-100 text-primary-800">
                              {t.published}
                            </span>
                          </div>
                        </div>
                        <p className="text-gray-600 mb-4">{assessment.description}</p>

                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm text-gray-600">
                          <div>
                            <span className="font-medium">{t.bloomLevel}</span>
                            <div>{capitalizeFirst(assessment.bloom_level)}</div>
                          </div>
                          <div>
                            <span className="font-medium">{t.questions}</span>
                            <div>{assessment.questions_count}</div>
                          </div>
                          <div>
                            <span className="font-medium">{t.created}</span>
                            <div>{formatDate(assessment.created_at)}</div>
                          </div>
                          <div>
                            <span className="font-medium">{t.maxAttempts}</span>
                            <div>{assessment.assignment_settings?.max_attempts || t.unlimited}</div>
                          </div>
                        </div>

                        {/* Individual Assessment Performance Metrics */}
                        {assessmentStats[assessment.id] && (
                          <div className="mt-4 p-4 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg border border-blue-100">
                            <h4 className="text-sm font-semibold text-gray-900 mb-3 flex items-center gap-2">
                              <BarChart3 className="w-4 h-4 text-blue-600" />
                              {t.performanceOverview}
                            </h4>
                            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                              <div className="bg-white p-2 rounded border">
                                <span className="text-gray-600">{t.completed}</span>
                                <div className="text-sm font-semibold text-green-700">
                                  {assessmentStats[assessment.id].completed_students}
                                </div>
                              </div>
                              <div className="bg-white p-2 rounded border">
                                <span className="text-gray-600">{t.avgScoreShort}</span>
                                <div className="text-sm font-semibold text-blue-700">
                                  {assessmentStats[assessment.id].average_score.toFixed(1)}%
                                </div>
                              </div>
                              <div className="bg-white p-2 rounded border">
                                <span className="text-gray-600">{t.passRateShort}</span>
                                <div className="text-sm font-semibold text-purple-700">
                                  {assessmentStats[assessment.id].pass_rate.toFixed(1)}%
                                </div>
                              </div>
                              <div className="bg-white p-2 rounded border">
                                <span className="text-gray-600">{t.students}</span>
                                <div className="text-sm font-semibold text-orange-700">
                                  {assessmentStats[assessment.id].total_students}
                                </div>
                              </div>
                            </div>
                          </div>
                        )}

                        {assessment.assignment_settings?.due_date && (
                          <div className="mt-2 text-sm text-gray-600">
                            <span className="font-medium">{t.dueDate}</span> {formatDate(assessment.assignment_settings.due_date)}
                          </div>
                        )}
                      </div>

                      <div className="flex flex-col space-y-2 ml-4">
                        <div className="flex space-x-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => navigate(`/teacher/assessment/${assessment.id}/content`)}
                            icon={Eye}
                          >
                            {t.view}
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => navigate(`/teacher/assessment/${assessment.id}/results`)}
                            icon={BarChart3}
                          >
                            {t.analytics}
                          </Button>
                        </div>
                        <div className="flex space-x-2">
                          <Button
                            variant="ghost"
                            size="sm"
                            icon={Trash2}
                            className="text-error-600 hover:text-error-700"
                            onClick={() => setDeleteModal({ show: true, assessment })}
                          >
                            {t.delete}
                          </Button>
                        </div>
                      </div>
                    </div>
                  </Card>
                );
              })
            )}
          </div>
        </div>

        {/* Delete Confirmation Modal */}
        <Modal
          isOpen={deleteModal.show}
          onClose={() => setDeleteModal({ show: false, assessment: null })}
          title={t.deleteAssessment}
        >
          <div className="space-y-4">
            <div className="flex items-center space-x-3 p-4 bg-red-50 rounded-lg">
              <Trash2 className="w-6 h-6 text-red-600" />
              <div>
                <h4 className="font-medium text-red-900">{t.deleteConfirm}</h4>
                <p className="text-sm text-red-700">
                  {t.deleteWarning} "{deleteModal.assessment?.topic}" {t.andAllData}
                </p>
              </div>
            </div>

            <div className="flex justify-end space-x-3">
              <Button
                variant="outline"
                onClick={() => setDeleteModal({ show: false, assessment: null })}
                disabled={deleting}
              >
                {t.cancel}
              </Button>
              <Button
                variant="danger"
                onClick={handleDeleteAssessment}
                loading={deleting}
              >
                {t.deleteBtn}
              </Button>
            </div>
          </div>
        </Modal>
      </div>
    </Layout>
  );
};

export default TeacherDashboard;