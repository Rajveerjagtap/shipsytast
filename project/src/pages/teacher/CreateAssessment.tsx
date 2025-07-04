import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Sparkles } from 'lucide-react';
import Layout from '../../components/layout/Layout';
import Card from '../../components/ui/Card';
import Button from '../../components/ui/Button';
import Input from '../../components/ui/Input';
import Select from '../../components/ui/Select';
import IntegratedLessonSelector from '../../components/ui/IntegratedLessonSelector';
import { API_ENDPOINTS } from '../../config/api';

const translations = {
  en: {
    back: "Back to Dashboard",
    createAssessment: "Create Assessment",
    description: "Description",
    descriptionPlaceholder: "Provide a detailed description of what this assessment will cover...",
    descriptionHelper: "Describe the learning objectives and scope of this assessment",
    topic: "Topic",
    topicPlaceholder: "e.g., Photosynthesis in Plants",
    topicHelper: "Enter the main topic or subject for this assessment",
    bloom: "Bloom's Taxonomy Level",
    bloomPlaceholder: "Select cognitive level",
    grade: "Grade Level",
    numQuestions: "Number of Questions for Final Assessment",
    numQuestionsHelper: "Recommended: 10-20 questions for optimal assessment",
    aiTitle: "AI-Powered Content Generation",
    aiDesc: "Our AI will create comprehensive learning content including:",
    aiList1: "• Educational content divided into 3 learning sections",
    aiList2: "• In-learning assessments (2 MCQ questions after each section)",
    aiList3: "• Final assessment with customized questions",
    aiList4: "• Questions aligned with your selected Bloom's taxonomy level",
    cancel: "Cancel",
    generate: "Generate Assessment",
    generating: "Generating Assessment...",
    switchToHindi: "Switch to Hindi",
    switchToEnglish: "Switch to English",
    lessonContentTitle: "Lesson Content Integration (Optional)",
    lessonContentDesc: "Use pre-uploaded NCERT lesson content to enhance your assessment with structured educational material.",
    skipLessonContent: "Skip and create without lesson content",
    useLessonContent: "Use selected lesson content"
  },
  hi: {
    back: "डैशबोर्ड पर वापस जाएं",
    createAssessment: "मूल्यांकन बनाएं",
    description: "विवरण",
    descriptionPlaceholder: "इस मूल्यांकन में क्या शामिल होगा, इसका विस्तृत विवरण दें...",
    descriptionHelper: "इस मूल्यांकन के अधिगम उद्देश्यों और दायरे का वर्णन करें",
    topic: "विषय",
    topicPlaceholder: "जैसे, पौधों में प्रकाश संश्लेषण",
    topicHelper: "इस मूल्यांकन के लिए मुख्य विषय या विषय दर्ज करें",
    bloom: "ब्लूम की टैक्सोनॉमी स्तर",
    bloomPlaceholder: "संज्ञानात्मक स्तर चुनें",
    grade: "कक्षा स्तर",
    numQuestions: "अंतिम मूल्यांकन के लिए प्रश्नों की संख्या",
    numQuestionsHelper: "सुझावित: इष्टतम मूल्यांकन के लिए 10-20 प्रश्न",
    aiTitle: "AI-संचालित सामग्री निर्माण",
    aiDesc: "हमारा AI व्यापक अधिगम सामग्री बनाएगा जिसमें शामिल है:",
    aiList1: "• 3 अधिगम खंडों में विभाजित शैक्षिक सामग्री",
    aiList2: "• अधिगम-मध्य मूल्यांकन (प्रत्येक खंड के बाद 2 MCQ प्रश्न)",
    aiList3: "• अनुकूलित प्रश्नों के साथ अंतिम मूल्यांकन",
    aiList4: "• आपके चयनित ब्लूम टैक्सोनॉमी स्तर के साथ संरेखित प्रश्न",
    cancel: "रद्द करें",
    generate: "मूल्यांकन बनाएं",
    generating: "मूल्यांकन बनाया जा रहा है...",
    switchToHindi: "हिंदी में बदलें",
    switchToEnglish: "अंग्रेज़ी में बदलें",
    lessonContentTitle: "पाठ सामग्री एकीकरण (वैकल्पिक)",
    lessonContentDesc: "अपने मूल्यांकन को संरचित शैक्षिक सामग्री के साथ बढ़ाने के लिए पूर्व-अपलोड की गई NCERT पाठ सामग्री का उपयोग करें।",
    skipLessonContent: "छोड़ें और बिना पाठ सामग्री के बनाएं",
    useLessonContent: "चयनित पाठ सामग्री का उपयोग करें"
  }
};

const bloomLevels = [
  { value: 'remember', label: { en: 'Remember - Recall facts and basic concepts', hi: 'याद रखें - तथ्यों और मूल अवधारणाओं को याद करें' } },
  { value: 'understand', label: { en: 'Understand - Explain ideas or concepts', hi: 'समझें - विचारों या अवधारणाओं को समझाएं' } },
  { value: 'apply', label: { en: 'Apply - Use information in new situations', hi: 'लागू करें - नई परिस्थितियों में जानकारी का उपयोग करें' } },
  { value: 'analyze', label: { en: 'Analyze - Draw connections among ideas', hi: 'विश्लेषण करें - विचारों के बीच संबंध बनाएं' } },
  { value: 'evaluate', label: { en: 'Evaluate - Justify a stand or decision', hi: 'मूल्यांकन करें - किसी निर्णय या स्थिति को उचित ठहराएं' } },
  { value: 'create', label: { en: 'Create - Produce new or original work', hi: 'निर्माण करें - नया या मौलिक कार्य तैयार करें' } },
];

const grades = [
  { value: 'grade-6', label: { en: 'Grade 6', hi: 'कक्षा 6' } },
  { value: 'grade-7', label: { en: 'Grade 7', hi: 'कक्षा 7' } },
  { value: 'grade-8', label: { en: 'Grade 8', hi: 'कक्षा 8' } },
  { value: 'grade-9', label: { en: 'Grade 9', hi: 'कक्षा 9' } },
  { value: 'grade-10', label: { en: 'Grade 10', hi: 'कक्षा 10' } },
  { value: 'grade-11', label: { en: 'Grade 11', hi: 'कक्षा 11' } },
  { value: 'grade-12', label: { en: 'Grade 12', hi: 'कक्षा 12' } },
];

const CreateAssessment: React.FC = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [lang, setLang] = useState<'en' | 'hi'>('en');
  const [lessonContent, setLessonContent] = useState<string>('');
  const [useLessonContent, setUseLessonContent] = useState(false);
  const t = translations[lang];
  const [formData, setFormData] = useState({
    topic: '',
    description: '',
    bloom_level: 'remember',
    num_questions: 5,
    pdf_content: '',
    grade_level: 'grade-6',
  });

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: name === 'num_questions' ? parseInt(value) || 0 : value
    }));
  };

  // Handle lesson content selection
  const handleLessonContentSelected = (content: string, useAutoContent: boolean) => {
    setLessonContent(content);
    setUseLessonContent(useAutoContent);

    // Update form data with lesson content if using auto content
    if (useAutoContent) {
      setFormData(prev => ({
        ...prev,
        pdf_content: content
      }));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      // Include lesson content in the payload if selected
      const payload = {
        ...formData,
        pdf_content: useLessonContent ? lessonContent : formData.pdf_content
      };

      const response = await fetch(API_ENDPOINTS.createAssessment, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Failed to create assessment: ${response.status} - ${errorText}`);
      }

      const assessmentData = await response.json();

      // Navigate to content view with generated assessment
      navigate(`/teacher/assessment/${assessmentData.assessment_id}/content`, {
        state: { assessmentData }
      });
    } catch (error) {
      console.error('Error creating assessment:', error);
      alert(`Failed to create assessment: ${error instanceof Error ? error.message : 'Please try again.'}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Layout>
      <div className="max-w-3xl mx-auto space-y-8">
        <div className="flex items-center space-x-4">
          <Button
            variant="ghost"
            onClick={() => navigate('/teacher')}
            icon={ArrowLeft}
          >
            {t.back}
          </Button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{t.createAssessment}</h1>
            <p className="text-gray-600">{t.aiDesc}</p>
          </div>
          <button
            className="ml-2 px-4 py-2 rounded bg-gray-200 hover:bg-gray-300 text-sm"
            onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}
          >
            {lang === 'en' ? t.switchToHindi : t.switchToEnglish}
          </button>
        </div>

        <Card>
          <form onSubmit={handleSubmit} className="space-y-6">
            <div className="space-y-6">
              <Input
                label={t.topic}
                name="topic"
                value={formData.topic}
                onChange={handleChange}
                placeholder={t.topicPlaceholder}
                helperText={t.topicHelper}
                required
              />

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  {t.description}
                </label>
                <textarea
                  name="description"
                  value={formData.description}
                  onChange={handleChange}
                  rows={3}
                  className="block w-full px-3 py-2 border border-gray-300 rounded-lg shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500 transition-colors duration-200"
                  placeholder={t.descriptionPlaceholder}
                  required
                />
                <p className="text-sm text-gray-500 mt-1">
                  {t.descriptionHelper}
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Select
                  label={t.bloom}
                  name="bloom_level"
                  value={formData.bloom_level}
                  onChange={handleChange}
                  options={bloomLevels.map(level => ({
                    value: level.value,
                    label: level.label[lang]
                  }))}
                  placeholder={t.bloomPlaceholder}
                  required
                />

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    {t.grade}
                  </label>
                  <select
                    name="grade_level"
                    value={formData.grade_level || 'grade-6'}
                    onChange={handleChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                    required
                  >
                    {grades.map((grade) => (
                      <option key={grade.value} value={grade.value}>
                        {grade.label[lang]}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <Input
                label={t.numQuestions}
                name="num_questions"
                type="number"
                value={formData.num_questions}
                onChange={handleChange}
                min={5}
                max={50}
                helperText={t.numQuestionsHelper}
                required
              />
            </div>

            {/* Lesson Content Integration Section */}
            <IntegratedLessonSelector
              onContentSelected={handleLessonContentSelected}
              selectedGrade={parseInt(formData.grade_level.split('-')[1]) || 6}
              className="mb-6"
            />

            <div className="bg-primary-50 p-6 rounded-xl">
              <h3 className="text-lg font-semibold text-primary-900 mb-2">{t.aiTitle}</h3>
              <p className="text-primary-700 mb-4">
                {t.aiDesc}
              </p>
              <ul className="text-primary-700 space-y-1 text-sm">
                <li>{t.aiList1}</li>
                <li>{t.aiList2}</li>
                <li>{t.aiList3}</li>
                <li>{t.aiList4}</li>
              </ul>
            </div>

            <div className="flex justify-end space-x-4">
              <Button
                type="button"
                variant="outline"
                onClick={() => navigate('/teacher')}
              >
                {t.cancel}
              </Button>
              <Button
                type="submit"
                loading={loading}
                icon={Sparkles}
              >
                {loading ? t.generating : t.generate}
              </Button>
            </div>
          </form>
        </Card>
      </div>
    </Layout>
  );
};

export default CreateAssessment;