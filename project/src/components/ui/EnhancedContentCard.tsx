import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { BookOpen, Sparkles, Clock, Target, ArrowRight } from 'lucide-react';
import Card from './Card';
import Button from './Button';
import { API_ENDPOINTS } from '../../config/api';

interface EducationalContent {
  id: string;
  lesson_content_id: string;
  content_title: string;
  content_summary?: string;
  grade: number;
  subject: string;
  generation_status: string;
  created_at: string;
  content_data?: {
    estimated_time?: number;
    difficulty_level?: string;
    learning_objectives?: string[];
  };
}

interface EnhancedContentCardProps {
  className?: string;
}

const EnhancedContentCard: React.FC<EnhancedContentCardProps> = ({ className = '' }) => {
  const navigate = useNavigate();
  const [contents, setContents] = useState<EducationalContent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string>('');

  useEffect(() => {
    loadEnhancedContent();
  }, []);

  const loadEnhancedContent = async () => {
    try {
      setLoading(true);
      // For now, we'll get all lesson content and then check for generated content
      // In a real app, you'd have an endpoint specifically for student-accessible content
      const response = await fetch(`${API_ENDPOINTS.getLessonContent}?limit=10`);

      if (!response.ok) {
        throw new Error('Failed to load content');
      }

      const lessons = await response.json();

      // Get enhanced content for each lesson
      const enhancedContents: EducationalContent[] = [];

      for (const lesson of lessons) {
        try {
          const contentResponse = await fetch(API_ENDPOINTS.getEducationalContentByLesson(lesson.id));
          if (contentResponse.ok) {
            const lessonContents = await contentResponse.json();
            enhancedContents.push(...lessonContents.filter((c: EducationalContent) => c.generation_status === 'completed'));
          }
        } catch (error) {
          // Ignore errors for individual lessons
          console.error(`Error loading content for lesson ${lesson.id}:`, error);
        }
      }

      setContents(enhancedContents);
    } catch (error) {
      console.error('Error loading enhanced content:', error);
      setError('Failed to load enhanced content');
    } finally {
      setLoading(false);
    }
  };

  const handleViewContent = (contentId: string) => {
    navigate(`/student/content/${contentId}`);
  };

  if (loading) {
    return (
      <Card className={className}>
        <div className="flex items-center space-x-3 mb-4">
          <Sparkles className="h-6 w-6 text-purple-600" />
          <h3 className="text-lg font-semibold text-gray-900">Enhanced Learning Content</h3>
        </div>
        <div className="text-center py-8">
          <div className="animate-pulse">
            <div className="h-4 bg-gray-200 rounded w-3/4 mx-auto mb-2"></div>
            <div className="h-4 bg-gray-200 rounded w-1/2 mx-auto"></div>
          </div>
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className={className}>
        <div className="flex items-center space-x-3 mb-4">
          <Sparkles className="h-6 w-6 text-purple-600" />
          <h3 className="text-lg font-semibold text-gray-900">Enhanced Learning Content</h3>
        </div>
        <div className="text-center py-8">
          <p className="text-gray-600">Unable to load enhanced content at this time.</p>
        </div>
      </Card>
    );
  }

  if (contents.length === 0) {
    return (
      <Card className={className}>
        <div className="flex items-center space-x-3 mb-4">
          <Sparkles className="h-6 w-6 text-purple-600" />
          <h3 className="text-lg font-semibold text-gray-900">Enhanced Learning Content</h3>
        </div>
        <div className="text-center py-8">
          <BookOpen className="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <h4 className="text-lg font-medium text-gray-900 mb-2">No Enhanced Content Available</h4>
          <p className="text-gray-600">
            Your teachers haven't generated any enhanced content yet. Check back later!
          </p>
        </div>
      </Card>
    );
  }

  return (
    <Card className={className}>
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center space-x-3">
          <Sparkles className="h-6 w-6 text-purple-600" />
          <h3 className="text-lg font-semibold text-gray-900">Enhanced Learning Content</h3>
        </div>
        <span className="text-sm text-gray-500">{contents.length} available</span>
      </div>

      <div className="space-y-3 max-h-64 overflow-y-auto">
        {contents.map((content) => (
          <div
            key={content.id}
            className="p-4 bg-gradient-to-r from-purple-50 to-blue-50 border border-purple-200 rounded-lg hover:shadow-md transition-shadow"
          >
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <h4 className="font-medium text-gray-900 mb-1">
                  {content.content_title}
                </h4>
                <p className="text-sm text-gray-600 mb-2">
                  Grade {content.grade} • {content.subject}
                </p>

                {content.content_summary && (
                  <p className="text-sm text-gray-700 mb-3 line-clamp-2">
                    {content.content_summary}
                  </p>
                )}

                <div className="flex items-center space-x-4 text-xs text-gray-500">
                  {content.content_data?.estimated_time && (
                    <div className="flex items-center space-x-1">
                      <Clock className="h-3 w-3" />
                      <span>{content.content_data.estimated_time} min</span>
                    </div>
                  )}

                  {content.content_data?.difficulty_level && (
                    <div className="flex items-center space-x-1">
                      <Target className="h-3 w-3" />
                      <span className="capitalize">{content.content_data.difficulty_level}</span>
                    </div>
                  )}

                  {content.content_data?.learning_objectives && (
                    <div className="flex items-center space-x-1">
                      <BookOpen className="h-3 w-3" />
                      <span>{content.content_data.learning_objectives.length} objectives</span>
                    </div>
                  )}
                </div>
              </div>

              <Button
                size="sm"
                variant="outline"
                onClick={() => handleViewContent(content.id)}
                icon={ArrowRight}
                className="ml-4 flex-shrink-0"
              >
                Study
              </Button>
            </div>
          </div>
        ))}
      </div>

      {contents.length > 3 && (
        <div className="mt-4 text-center">
          <Button
            variant="ghost"
            size="sm"
            className="text-purple-600 hover:text-purple-700"
          >
            View All Enhanced Content
          </Button>
        </div>
      )}
    </Card>
  );
};

export default EnhancedContentCard;
