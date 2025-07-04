import React, { useState, useEffect } from 'react';
import { Sparkles, Eye, Loader, CheckCircle, AlertCircle, BookOpen } from 'lucide-react';
import Button from './Button';
import Card from './Card';
import Modal from './Modal';
import { API_ENDPOINTS } from '../../config/api';

interface LessonContent {
  id: string;
  grade: number;
  subject: string;
  lesson_title: string;
  raw_text: string;
  cleaned_markdown: string;
  word_count: number;
}

interface EducationalContent {
  id: string;
  lesson_content_id: string;
  content_title: string;
  content_data?: any;
  content_summary?: string;
  generation_status: string;
  created_at: string;
  updated_at: string;
}

interface ContentGeneratorProps {
  lessonContent: LessonContent;
  onContentGenerated?: (content: EducationalContent) => void;
  className?: string;
}

const ContentGenerator: React.FC<ContentGeneratorProps> = ({
  lessonContent,
  onContentGenerated,
  className = ''
}) => {
  const [selectedText, setSelectedText] = useState<string>('');
  const [additionalInstructions, setAdditionalInstructions] = useState<string>('');
  const [contentTitle, setContentTitle] = useState<string>('');
  const [bloomLevel, setBloomLevel] = useState<string>('understand');
  const [generating, setGenerating] = useState(false);
  const [generatedContent, setGeneratedContent] = useState<EducationalContent | null>(null);
  const [showPreview, setShowPreview] = useState(false);
  const [generationProgress, setGenerationProgress] = useState<string>('');

  // Initialize with lesson title
  useEffect(() => {
    if (lessonContent?.lesson_title && !contentTitle) {
      setContentTitle(`Enhanced: ${lessonContent.lesson_title}`);
    }
  }, [lessonContent, contentTitle]);

  const handleTextSelection = () => {
    const selection = window.getSelection();
    if (selection && selection.toString().trim()) {
      const selectedText = selection.toString().trim();
      setSelectedText(selectedText);
    }
  };

  const handleGenerateContent = async () => {
    if (!contentTitle.trim()) {
      alert('Please provide a title for the content');
      return;
    }

    setGenerating(true);
    setGenerationProgress('Initializing content generation...');

    try {
      const requestBody = {
        lesson_content_id: lessonContent.id,
        selected_text_excerpt: selectedText || null,
        additional_instructions: additionalInstructions || null,
        content_title: contentTitle.trim(),
        bloom_level: bloomLevel
      };

      const response = await fetch(API_ENDPOINTS.generateEducationalContent, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody)
      });

      if (!response.ok) {
        throw new Error('Failed to start content generation');
      }

      const result = await response.json();
      const contentId = result.id;

      setGenerationProgress('Content generation in progress...');

      // Poll for completion
      const pollForCompletion = async () => {
        let attempts = 0;
        const maxAttempts = 30; // 5 minutes max

        const poll = async () => {
          attempts++;

          try {
            const statusResponse = await fetch(API_ENDPOINTS.getContentGenerationStatus(contentId));
            if (!statusResponse.ok) {
              throw new Error('Failed to get generation status');
            }

            const status = await statusResponse.json();

            if (status.status === 'completed') {
              // Get the complete content
              const contentResponse = await fetch(API_ENDPOINTS.getEducationalContent(contentId));
              if (contentResponse.ok) {
                const content = await contentResponse.json();
                setGeneratedContent(content);
                setGenerationProgress('Content generated successfully!');
                onContentGenerated?.(content);
              }
            } else if (status.status === 'failed') {
              throw new Error('Content generation failed');
            } else if (attempts < maxAttempts) {
              setGenerationProgress(`Generating content... (${attempts}/${maxAttempts})`);
              setTimeout(poll, 10000); // Poll every 10 seconds
            } else {
              throw new Error('Content generation timed out');
            }
          } catch (error) {
            console.error('Error polling status:', error);
            setGenerationProgress('Error occurred during generation');
          }
        };

        poll();
      };

      pollForCompletion();

    } catch (error) {
      console.error('Error generating content:', error);
      setGenerationProgress('Error generating content. Please try again.');
    } finally {
      setGenerating(false);
    }
  };

  const renderContentPreview = () => {
    if (!generatedContent?.content_data) return null;

    const data = generatedContent.content_data;

    return (
      <div className="space-y-6">
        <div>
          <h3 className="text-lg font-semibold text-gray-900 mb-2">
            {generatedContent.content_title}
          </h3>
          {generatedContent.content_summary && (
            <p className="text-gray-600 text-sm mb-4">
              {generatedContent.content_summary}
            </p>
          )}
        </div>

        {data.introduction && (
          <div>
            <h4 className="font-medium text-gray-900 mb-2">Introduction</h4>
            <p className="text-gray-700 text-sm">{data.introduction}</p>
          </div>
        )}

        {data.learning_objectives && (
          <div>
            <h4 className="font-medium text-gray-900 mb-2">Learning Objectives</h4>
            <ul className="list-disc list-inside space-y-1">
              {data.learning_objectives.map((objective: string, index: number) => (
                <li key={index} className="text-gray-700 text-sm">{objective}</li>
              ))}
            </ul>
          </div>
        )}

        {data.key_concepts && (
          <div>
            <h4 className="font-medium text-gray-900 mb-2">Key Concepts</h4>
            <div className="space-y-2">
              {data.key_concepts.map((concept: any, index: number) => (
                <div key={index} className="bg-blue-50 p-2 rounded">
                  <strong className="text-blue-900 text-sm">{concept.term}:</strong>
                  <span className="text-blue-800 text-sm ml-2">{concept.definition}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {data.practice_questions && data.practice_questions.length > 0 && (
          <div>
            <h4 className="font-medium text-gray-900 mb-2">
              Practice Questions ({data.practice_questions.length})
            </h4>
            <div className="bg-green-50 p-3 rounded">
              <p className="text-green-800 text-sm">
                Practice questions have been generated and are ready for student use.
              </p>
            </div>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className={`space-y-6 ${className}`}>
      <Card>
        <div className="space-y-4">
          <div className="flex items-center space-x-2">
            <Sparkles className="h-5 w-5 text-purple-600" />
            <h3 className="text-lg font-semibold text-gray-900">
              AI Content Generator
            </h3>
          </div>

          {/* Content Title */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Content Title
            </label>
            <input
              type="text"
              value={contentTitle}
              onChange={(e) => setContentTitle(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
              placeholder="Enter a title for the enhanced content"
            />
          </div>

          {/* PDF Content with Text Selection */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              PDF Content (Select text to enhance specific sections)
            </label>
            <div
              className="max-h-48 overflow-y-auto p-3 bg-gray-50 border rounded-md cursor-text"
              onMouseUp={handleTextSelection}
            >
              <div className="text-sm text-gray-700 whitespace-pre-wrap">
                {lessonContent.cleaned_markdown || lessonContent.raw_text}
              </div>
            </div>
            {selectedText && (
              <div className="mt-2 p-2 bg-blue-50 border border-blue-200 rounded">
                <div className="flex items-center space-x-2 mb-1">
                  <BookOpen className="h-4 w-4 text-blue-600" />
                  <span className="text-sm font-medium text-blue-900">Selected Text:</span>
                </div>
                <p className="text-sm text-blue-800 truncate">
                  "{selectedText.substring(0, 100)}..."
                </p>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => setSelectedText('')}
                  className="mt-1 text-blue-600 hover:text-blue-800"
                >
                  Clear Selection
                </Button>
              </div>
            )}
          </div>

          {/* Additional Instructions */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Additional Instructions (Optional)
            </label>
            <textarea
              value={additionalInstructions}
              onChange={(e) => setAdditionalInstructions(e.target.value)}
              rows={3}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
              placeholder="Add specific instructions for content generation (e.g., 'Focus on practical examples', 'Include more visual descriptions', etc.)"
            />
          </div>

          {/* Bloom Level */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Learning Level
            </label>
            <select
              value={bloomLevel}
              onChange={(e) => setBloomLevel(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-purple-500"
            >
              <option value="remember">Remember (Basic Knowledge)</option>
              <option value="understand">Understand (Comprehension)</option>
              <option value="apply">Apply (Application)</option>
              <option value="analyze">Analyze (Analysis)</option>
              <option value="evaluate">Evaluate (Evaluation)</option>
              <option value="create">Create (Synthesis)</option>
            </select>
          </div>

          {/* Generate Button */}
          <div className="flex space-x-3">
            <Button
              onClick={handleGenerateContent}
              disabled={generating || !contentTitle.trim()}
              loading={generating}
              icon={generating ? Loader : Sparkles}
              className="flex-1"
            >
              {generating ? 'Generating...' : 'Generate Enhanced Content'}
            </Button>

            {generatedContent && (
              <Button
                variant="outline"
                onClick={() => setShowPreview(true)}
                icon={Eye}
              >
                Preview
              </Button>
            )}
          </div>

          {/* Progress Indicator */}
          {generationProgress && (
            <div className="flex items-center space-x-2 p-3 bg-blue-50 border border-blue-200 rounded">
              {generating ? (
                <Loader className="h-4 w-4 text-blue-600 animate-spin" />
              ) : generatedContent ? (
                <CheckCircle className="h-4 w-4 text-green-600" />
              ) : (
                <AlertCircle className="h-4 w-4 text-red-600" />
              )}
              <span className="text-sm text-gray-700">{generationProgress}</span>
            </div>
          )}
        </div>
      </Card>

      {/* Preview Modal */}
      <Modal
        isOpen={showPreview}
        onClose={() => setShowPreview(false)}
        title="Generated Content Preview"
        size="xl"
      >
        <div className="max-h-96 overflow-y-auto">
          {renderContentPreview()}
        </div>
      </Modal>
    </div>
  );
};

export default ContentGenerator;
