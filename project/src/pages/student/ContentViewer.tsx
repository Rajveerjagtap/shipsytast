import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  BookOpen, ArrowLeft, Clock, Target, Lightbulb, CheckCircle,
  AlertCircle, Loader, FileText, PenTool
} from 'lucide-react';
import Layout from '../../components/layout/Layout';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import { API_ENDPOINTS } from '../../config/api';

interface EducationalContent {
  id: string;
  lesson_content_id: string;
  content_title: string;
  content_data?: any;
  content_summary?: string;
  grade: number;
  subject: string;
  generation_status: string;
  created_at: string;
  updated_at: string;
}

const StudentContentViewer: React.FC = () => {
  const { contentId } = useParams<{ contentId: string }>();
  const navigate = useNavigate();
  const [content, setContent] = useState<EducationalContent | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>('');
  const [activeSection, setActiveSection] = useState<string>('overview');

  useEffect(() => {
    if (contentId) {
      loadContent();
    }
  }, [contentId]);

  const loadContent = async () => {
    try {
      setLoading(true);
      const response = await fetch(API_ENDPOINTS.getEducationalContent(contentId!));

      if (!response.ok) {
        throw new Error('Content not found');
      }

      const data = await response.json();
      setContent(data);
    } catch (error) {
      console.error('Error loading content:', error);
      setError('Failed to load content. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const renderLoadingState = () => (
    <div className="flex items-center justify-center py-12">
      <div className="text-center">
        <Loader className="h-8 w-8 text-blue-600 animate-spin mx-auto mb-4" />
        <p className="text-gray-600">Loading content...</p>
      </div>
    </div>
  );

  const renderErrorState = () => (
    <div className="flex items-center justify-center py-12">
      <div className="text-center">
        <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">Content Not Available</h3>
        <p className="text-gray-600 mb-4">{error}</p>
        <Button onClick={() => navigate('/student')} variant="outline">
          Back to Dashboard
        </Button>
      </div>
    </div>
  );

  const renderContentSection = (section: string) => {
    if (!content?.content_data) return null;

    const data = content.content_data;

    switch (section) {
      case 'overview':
        return (
          <div className="space-y-6">
            {data.introduction && (
              <div>
                <h3 className="text-xl font-semibold text-gray-900 mb-3">
                  Introduction
                </h3>
                <div className="prose max-w-none">
                  <p className="text-gray-700 leading-relaxed">{data.introduction}</p>
                </div>
              </div>
            )}

            {data.learning_objectives && (
              <Card>
                <div className="flex items-center space-x-2 mb-4">
                  <Target className="h-5 w-5 text-green-600" />
                  <h4 className="font-semibold text-gray-900">Learning Objectives</h4>
                </div>
                <ul className="space-y-2">
                  {data.learning_objectives.map((objective: string, index: number) => (
                    <li key={index} className="flex items-start space-x-2">
                      <CheckCircle className="h-4 w-4 text-green-500 mt-0.5 flex-shrink-0" />
                      <span className="text-gray-700">{objective}</span>
                    </li>
                  ))}
                </ul>
              </Card>
            )}

            {data.summary && (
              <Card className="bg-blue-50 border-blue-200">
                <div className="flex items-center space-x-2 mb-3">
                  <FileText className="h-5 w-5 text-blue-600" />
                  <h4 className="font-semibold text-blue-900">Summary</h4>
                </div>
                <p className="text-blue-800">{data.summary}</p>
              </Card>
            )}
          </div>
        );

      case 'content':
        return (
          <div className="space-y-6">
            {data.main_content && Array.isArray(data.main_content) ? (
              data.main_content.map((section: any, index: number) => (
                <Card key={index}>
                  <h3 className="text-lg font-semibold text-gray-900 mb-3">
                    {section.title}
                  </h3>
                  <div className="prose max-w-none">
                    <p className="text-gray-700 leading-relaxed whitespace-pre-wrap">
                      {section.content}
                    </p>
                  </div>
                </Card>
              ))
            ) : data.main_content && typeof data.main_content === 'object' ? (
              Object.entries(data.main_content).map(([key, section]: [string, any]) => (
                <Card key={key}>
                  <h3 className="text-lg font-semibold text-gray-900 mb-3">
                    {section.title}
                  </h3>
                  <div className="prose max-w-none">
                    <p className="text-gray-700 leading-relaxed whitespace-pre-wrap">
                      {section.content}
                    </p>
                  </div>
                </Card>
              ))
            ) : (
              <Card>
                <p className="text-gray-600">No detailed content available.</p>
              </Card>
            )}
          </div>
        );

      case 'concepts':
        return (
          <div className="space-y-4">
            {data.key_concepts && data.key_concepts.length > 0 ? (
              data.key_concepts.map((concept: any, index: number) => (
                <Card key={index} className="border-l-4 border-l-purple-500">
                  <div className="flex items-start space-x-3">
                    <Lightbulb className="h-5 w-5 text-purple-600 mt-0.5 flex-shrink-0" />
                    <div>
                      <h4 className="font-semibold text-gray-900 mb-1">
                        {concept.term}
                      </h4>
                      <p className="text-gray-700">{concept.definition}</p>
                    </div>
                  </div>
                </Card>
              ))
            ) : (
              <Card>
                <p className="text-gray-600">No key concepts available.</p>
              </Card>
            )}
          </div>
        );

      case 'examples':
        return (
          <div className="space-y-4">
            {data.examples && data.examples.length > 0 ? (
              data.examples.map((example: any, index: number) => (
                <Card key={index} className="bg-green-50 border-green-200">
                  <h4 className="font-semibold text-green-900 mb-2">
                    {example.title}
                  </h4>
                  <p className="text-green-800">{example.description}</p>
                </Card>
              ))
            ) : (
              <Card>
                <p className="text-gray-600">No examples available.</p>
              </Card>
            )}
          </div>
        );

      case 'practice':
        return (
          <div className="space-y-4">
            {data.practice_questions && data.practice_questions.length > 0 ? (
              data.practice_questions.map((question: any, index: number) => (
                <Card key={index}>
                  <div className="mb-3">
                    <span className="inline-block px-2 py-1 bg-blue-100 text-blue-800 text-xs font-medium rounded uppercase tracking-wide">
                      {question.type?.replace('_', ' ') || 'Question'}
                    </span>
                  </div>
                  <h4 className="font-medium text-gray-900 mb-3">
                    {index + 1}. {question.question}
                  </h4>

                  {question.options && (
                    <div className="space-y-2 mb-3">
                      {question.options.map((option: string, optIndex: number) => (
                        <div key={optIndex} className="flex items-center space-x-2">
                          <span className="w-6 h-6 rounded-full bg-gray-100 flex items-center justify-center text-sm font-medium">
                            {String.fromCharCode(65 + optIndex)}
                          </span>
                          <span className="text-gray-700">{option}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {question.correct_answer && (
                    <div className="mt-3 p-2 bg-green-50 border border-green-200 rounded">
                      <p className="text-sm text-green-800">
                        <strong>Correct Answer:</strong> {question.correct_answer}
                      </p>
                    </div>
                  )}
                </Card>
              ))
            ) : (
              <Card>
                <p className="text-gray-600">No practice questions available.</p>
              </Card>
            )}
          </div>
        );

      default:
        return null;
    }
  };

  if (loading) return <Layout>{renderLoadingState()}</Layout>;
  if (error || !content) return <Layout>{renderErrorState()}</Layout>;

  const navItems = [
    { id: 'overview', label: 'Overview', icon: BookOpen },
    { id: 'content', label: 'Content', icon: FileText },
    { id: 'concepts', label: 'Key Concepts', icon: Lightbulb },
    { id: 'examples', label: 'Examples', icon: PenTool },
    { id: 'practice', label: 'Practice', icon: Target },
  ];

  return (
    <Layout>
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center space-x-4">
            <Button
              variant="ghost"
              onClick={() => navigate('/student')}
              icon={ArrowLeft}
              size="sm"
            >
              Back to Dashboard
            </Button>
            <div>
              <h1 className="text-2xl font-bold text-gray-900">
                {content.content_title}
              </h1>
              <p className="text-gray-600">
                Grade {content.grade} • {content.subject}
              </p>
            </div>
          </div>

          {content.content_data?.estimated_time && (
            <div className="flex items-center space-x-2 text-gray-600">
              <Clock className="h-4 w-4" />
              <span className="text-sm">
                ~{content.content_data.estimated_time} minutes
              </span>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Navigation Sidebar */}
          <div className="lg:col-span-1">
            <Card>
              <nav className="space-y-1">
                {navItems.map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.id}
                      onClick={() => setActiveSection(item.id)}
                      className={`w-full flex items-center space-x-3 px-3 py-2 text-left rounded-md transition-colors ${activeSection === item.id
                          ? 'bg-blue-100 text-blue-700 font-medium'
                          : 'text-gray-700 hover:bg-gray-100'
                        }`}
                    >
                      <Icon className="h-4 w-4" />
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </nav>
            </Card>
          </div>

          {/* Content Area */}
          <div className="lg:col-span-3">
            {renderContentSection(activeSection)}
          </div>
        </div>
      </div>
    </Layout>
  );
};

export default StudentContentViewer;
