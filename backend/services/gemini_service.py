"""
Gemini AI Service for Educational Content Enhancement
"""

import os
import google.generativeai as genai
from typing import Dict, List, Optional
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GeminiContentEnhancer:
    """Service to enhance educational content using Gemini AI"""
    
    def __init__(self):
        # Configure Gemini AI
        api_key = os.getenv('GEMINI_API_KEY', 'your-gemini-api-key-here')
        if api_key == 'your-gemini-api-key-here':
            logger.warning("GEMINI_API_KEY not set. Using mock responses.")
            self.use_mock = True
        else:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
            self.use_mock = False
    
    def create_student_content_module(
        self, 
        raw_text: str, 
        grade: int, 
        subject: str, 
        lesson_title: str,
        chapter_number: Optional[int] = None
    ) -> Dict:
        """
        Create a comprehensive student content module from raw PDF text
        
        Args:
            raw_text: Extracted text from PDF
            grade: Student grade level
            subject: Subject area
            lesson_title: Title of the lesson
            chapter_number: Optional chapter number
            
        Returns:
            Dict containing enhanced content module
        """
        
        if self.use_mock:
            return self._create_mock_content_module(raw_text, grade, subject, lesson_title, chapter_number)
        
        try:
            prompt = self._build_content_enhancement_prompt(
                raw_text, grade, subject, lesson_title, chapter_number
            )
            
            response = self.model.generate_content(prompt)
            
            # Parse the structured response
            enhanced_content = self._parse_gemini_response(response.text)
            
            return enhanced_content
            
        except Exception as e:
            logger.error(f"Error enhancing content with Gemini: {str(e)}")
            # Fall back to mock content on error
            return self._create_mock_content_module(raw_text, grade, subject, lesson_title, chapter_number)
    
    def _build_content_enhancement_prompt(
        self, 
        raw_text: str, 
        grade: int, 
        subject: str, 
        lesson_title: str,
        chapter_number: Optional[int] = None
    ) -> str:
        """Build the prompt for Gemini AI to enhance content"""
        
        chapter_info = f"Chapter {chapter_number}: " if chapter_number else ""
        
        prompt = f"""
You are an expert educational content creator. Transform the following raw educational content into a comprehensive, engaging student learning module.

**Context:**
- Grade Level: {grade}
- Subject: {subject}
- Lesson: {chapter_info}{lesson_title}

**Raw Content:**
{raw_text}

**Instructions:**
Create a structured learning module in JSON format with the following components:

1. **enhanced_markdown**: Well-formatted markdown with:
   - Clear headings and subheadings
   - Key concepts highlighted
   - Examples and illustrations
   - Mathematical formulas properly formatted
   - Bullet points for lists

2. **learning_objectives**: 3-5 specific, measurable learning outcomes

3. **key_concepts**: Important terms and definitions (array of objects with "term" and "definition")

4. **examples**: Real-world examples and applications (array of objects with "title" and "description")

5. **practice_questions**: 5-8 questions of varying difficulty:
   - Multiple choice questions with 4 options and correct answer
   - Short answer questions
   - Application problems

6. **summary**: Concise summary of main points

7. **additional_resources**: Suggested further reading or activities

8. **difficulty_level**: "easy", "medium", or "hard" based on content complexity

9. **estimated_time**: Study time in minutes

10. **prerequisites**: Required prior knowledge

Ensure the content is:
- Age-appropriate for grade {grade}
- Aligned with {subject} curriculum standards
- Engaging and interactive
- Includes visual learning aids descriptions
- Provides multiple learning pathways

Return ONLY valid JSON format without any markdown code blocks or additional text.
"""
        
        return prompt
    
    def _parse_gemini_response(self, response_text: str) -> Dict:
        """Parse and validate the Gemini response"""
        
        try:
            # Remove any markdown code blocks if present
            cleaned_text = response_text.strip()
            if cleaned_text.startswith('```json'):
                cleaned_text = cleaned_text[7:]
            if cleaned_text.endswith('```'):
                cleaned_text = cleaned_text[:-3]
            cleaned_text = cleaned_text.strip()
            
            # Parse JSON
            content_module = json.loads(cleaned_text)
            
            # Validate required fields
            required_fields = [
                'enhanced_markdown', 'learning_objectives', 'key_concepts',
                'examples', 'practice_questions', 'summary'
            ]
            
            for field in required_fields:
                if field not in content_module:
                    logger.warning(f"Missing required field: {field}")
                    content_module[field] = self._get_default_value(field)
            
            return content_module
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {str(e)}")
            logger.error(f"Response text: {response_text[:500]}...")
            return self._create_fallback_content()
    
    def _get_default_value(self, field: str):
        """Get default value for missing fields"""
        defaults = {
            'enhanced_markdown': "# Content Processing\n\nContent is being processed...",
            'learning_objectives': ["Understand basic concepts"],
            'key_concepts': [{"term": "Key Term", "definition": "Important concept"}],
            'examples': [{"title": "Example", "description": "Example description"}],
            'practice_questions': [{"type": "multiple_choice", "question": "Sample question?", "options": ["A", "B", "C", "D"], "correct_answer": "A"}],
            'summary': "Content summary will be available shortly."
        }
        return defaults.get(field, "")
    
    def _create_fallback_content(self) -> Dict:
        """Create fallback content when Gemini fails"""
        return {
            "enhanced_markdown": "# Content Processing\n\nContent enhancement is temporarily unavailable. Please try again later.",
            "learning_objectives": ["Review the provided content", "Identify key concepts"],
            "key_concepts": [],
            "examples": [],
            "practice_questions": [],
            "summary": "Content processing encountered an issue.",
            "difficulty_level": "medium",
            "estimated_time": 30,
            "prerequisites": []
        }
    
    def _create_mock_content_module(
        self, 
        raw_text: str, 
        grade: int, 
        subject: str, 
        lesson_title: str,
        chapter_number: Optional[int] = None
    ) -> Dict:
        """Create mock enhanced content for testing"""
        
        # Extract first few sentences for summary
        sentences = raw_text.split('. ')[:3]
        summary = '. '.join(sentences) + '.' if sentences else "Mock summary content."
        
        chapter_prefix = f"Chapter {chapter_number}: " if chapter_number else ""
        
        return {
            "enhanced_markdown": f"""# {chapter_prefix}{lesson_title}

## 📚 Overview
{summary}

## 🎯 Key Learning Points

### Important Concepts
- Core concepts from the lesson content
- Fundamental principles and theories
- Practical applications and examples

### Visual Learning
*[Diagram descriptions and visual aids would be included here]*

## 💡 Understanding Through Examples

### Real-World Applications
- How this knowledge applies to everyday life
- Industry and career connections
- Problem-solving scenarios

## 🔍 Deep Dive

### Advanced Topics
For students ready to explore further:
- Extended concepts
- Research opportunities
- Cross-curricular connections

---

*This content has been enhanced with AI to provide a comprehensive learning experience tailored for Grade {grade} {subject} students.*
""",
            "learning_objectives": [
                f"Understand the fundamental concepts of {lesson_title}",
                f"Apply {subject} principles to solve problems",
                "Demonstrate knowledge through practical examples",
                "Connect lesson content to real-world scenarios"
            ],
            "key_concepts": [
                {
                    "term": "Core Concept",
                    "definition": "Fundamental idea central to understanding this lesson"
                },
                {
                    "term": "Key Principle", 
                    "definition": "Important rule or guideline that governs the subject matter"
                },
                {
                    "term": "Application",
                    "definition": "Practical use of the learned concepts in real situations"
                }
            ],
            "examples": [
                {
                    "title": "Everyday Example",
                    "description": f"How {lesson_title} concepts appear in daily life and common situations"
                },
                {
                    "title": "Scientific Application",
                    "description": f"Professional and academic applications of {lesson_title} principles"
                }
            ],
            "practice_questions": [
                {
                    "type": "multiple_choice",
                    "question": f"What is the main focus of {lesson_title}?",
                    "options": [
                        "Basic theoretical concepts",
                        "Practical applications only", 
                        "Both theory and practice",
                        "Advanced research topics"
                    ],
                    "correct_answer": "Both theory and practice"
                },
                {
                    "type": "short_answer",
                    "question": f"Explain one key concept from {lesson_title} in your own words."
                },
                {
                    "type": "application",
                    "question": f"Provide an example of how {lesson_title} concepts apply to real-world situations."
                }
            ],
            "summary": f"This lesson on {lesson_title} covers essential {subject} concepts for Grade {grade} students. Key learning includes theoretical understanding, practical applications, and real-world connections.",
            "additional_resources": [
                f"Interactive {subject} simulations",
                f"Grade {grade} {subject} textbook chapters",
                "Online practice exercises",
                "Educational videos and animations"
            ],
            "difficulty_level": "medium" if grade >= 9 else "easy",
            "estimated_time": 45 if grade >= 10 else 30,
            "prerequisites": [
                f"Basic {subject} knowledge",
                f"Grade {grade-1} mathematics" if subject.lower() in ['mathematics', 'science'] else f"Previous {subject} lessons"
            ]
        }

    def create_enhanced_educational_content(
        self, 
        pdf_text: str,
        additional_human_text: str = "",
        grade: int = 10, 
        subject: str = "General", 
        lesson_title: str = "",
        bloom_level: str = "understand"
    ) -> Dict:
        
        """
        Create enhanced educational content from PDF text and additional human input
        
        Args:
            pdf_text: Extracted text from PDF
            additional_human_text: Teacher's additional context/instructions
            grade: Student grade level
            subject: Subject area
            lesson_title: Title of the lesson
            bloom_level: Bloom's taxonomy level
            
        Returns:
            Dict containing comprehensive educational content
        """
        
        if self.use_mock:
            return self._create_mock_educational_content(pdf_text, additional_human_text, grade, subject, lesson_title)
        
        try:
            prompt = self._build_enhanced_content_prompt(
                pdf_text, additional_human_text, grade, subject, lesson_title, bloom_level
            )
            
            response = self.model.generate_content(prompt)
            
            # Parse the structured response
            enhanced_content = self._parse_enhanced_response(response.text)
            
            return enhanced_content
            
        except Exception as e:
            logger.error(f"Error enhancing content with Gemini: {str(e)}")
            # Fall back to mock content on error
            return self._create_mock_educational_content(pdf_text, additional_human_text, grade, subject, lesson_title)
    
    def _build_enhanced_content_prompt(
        self, 
        pdf_text: str,
        additional_human_text: str,
        grade: int, 
        subject: str, 
        lesson_title: str,
        bloom_level: str
    ) -> str:
        """Build comprehensive prompt for educational content generation"""
        
        prompt = f"""
You are an expert educational content creator. Create comprehensive, engaging educational content for students.

**Context:**
- Grade Level: {grade}
- Subject: {subject}
- Lesson: {lesson_title}
- Bloom's Level: {bloom_level}

**Source Content (from PDF):**
{pdf_text}

**Additional Teacher Instructions:**
{additional_human_text if additional_human_text else "No additional instructions provided."}

**Task:**
Create a complete educational module in JSON format with the following components:

1. **introduction**: Engaging introduction (2-3 paragraphs)
2. **learning_objectives**: 3-5 specific, measurable learning outcomes
3. **main_content**: Well-structured content divided into 3 sections:
   - section_1: {{"title": "...", "content": "..."}}
   - section_2: {{"title": "...", "content": "..."}}
   - section_3: {{"title": "...", "content": "..."}}
4. **key_concepts**: Array of important terms with definitions
5. **examples**: Real-world examples and applications
6. **practice_questions**: 6-8 varied questions:
   - Multiple choice (4 options each)
   - Short answer questions
   - Application problems
7. **summary**: Concise summary of main points
8. **additional_activities**: Suggested activities and exercises
9. **assessment_criteria**: How students will be evaluated
10. **estimated_time**: Study time in minutes
11. **difficulty_level**: "easy", "medium", or "hard"

**Content Requirements:**
- Age-appropriate for grade {grade}
- Aligned with {bloom_level} cognitive level
- Incorporate both PDF content and teacher instructions
- Include interactive elements and real-world connections
- Provide clear explanations with examples
- Use engaging, conversational tone

Return ONLY valid JSON format without markdown code blocks.
"""
        
        return prompt
    
    def _parse_enhanced_response(self, response_text: str) -> Dict:
        """Parse and validate the enhanced Gemini response"""
        
        try:
            # Remove any markdown code blocks if present
            cleaned_text = response_text.strip()
            if cleaned_text.startswith('```json'):
                cleaned_text = cleaned_text[7:]
            if cleaned_text.endswith('```'):
                cleaned_text = cleaned_text[:-3]
            cleaned_text = cleaned_text.strip()
            
            # Parse JSON
            content_module = json.loads(cleaned_text)
            
            # Validate and ensure required fields exist
            required_fields = [
                'introduction', 'learning_objectives', 'main_content',
                'key_concepts', 'examples', 'practice_questions', 'summary'
            ]
            
            for field in required_fields:
                if field not in content_module:
                    content_module[field] = self._get_enhanced_default_value(field)
            
            return content_module
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse enhanced Gemini response as JSON: {e}")
            return self._create_enhanced_fallback_content()
    
    def _get_enhanced_default_value(self, field: str):
        """Get default value for missing enhanced content fields"""
        defaults = {
            'introduction': "Welcome to this educational module. We'll explore key concepts and applications.",
            'learning_objectives': ["Understand the main concepts", "Apply knowledge to real situations"],
            'main_content': {
                'section_1': {'title': 'Introduction', 'content': 'Content overview and introduction.'},
                'section_2': {'title': 'Core Concepts', 'content': 'Main learning content and explanations.'},
                'section_3': {'title': 'Applications', 'content': 'Real-world applications and examples.'}
            },
            'key_concepts': [{"term": "Key Term", "definition": "Important concept definition"}],
            'examples': [{"title": "Example 1", "description": "Practical example description"}],
            'practice_questions': [
                {
                    "type": "multiple_choice",
                    "question": "Sample question?",
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correct_answer": "Option A"
                }
            ],
            'summary': "Content summary will be available shortly."
        }
        return defaults.get(field, "")
    
    def _create_enhanced_fallback_content(self) -> Dict:
        """Create fallback content when enhanced Gemini fails"""
        return {
            "introduction": "Content processing is temporarily unavailable. Please try again later.",
            "learning_objectives": ["Review the provided content", "Identify key concepts"],
            "main_content": {
                'section_1': {'title': 'Introduction', 'content': 'Content being processed...'},
                'section_2': {'title': 'Main Content', 'content': 'Content being processed...'},
                'section_3': {'title': 'Conclusion', 'content': 'Content being processed...'}
            },
            "key_concepts": [],
            "examples": [],
            "practice_questions": [],
            "summary": "Content processing encountered an issue.",
            "difficulty_level": "medium",
            "estimated_time": 30,
            "additional_activities": []
        }
    
    def _create_mock_educational_content(
        self, 
        pdf_text: str,
        additional_human_text: str,
        grade: int, 
        subject: str, 
        lesson_title: str
    ) -> Dict:
        """Create mock enhanced educational content for testing when API is unavailable"""
        
        # Extract first few sentences for summary
        sentences = pdf_text.split('. ')[:3] if pdf_text else []
        summary = '. '.join(sentences) + '.' if sentences else "Mock enhanced educational content module."
        
        additional_context = f"\n\nTeacher's Additional Context: {additional_human_text}" if additional_human_text else ""
        
        return {
            "introduction": f"""Welcome to this enhanced learning module on {lesson_title}! This content has been specifically designed for Grade {grade} {subject} students.

{summary}{additional_context}

This module will help you understand the key concepts through interactive examples, practice questions, and real-world applications.""",
            
            "learning_objectives": [
                f"Understand the fundamental concepts of {lesson_title}",
                f"Apply {subject} principles to solve practical problems",
                "Analyze examples and case studies related to the topic",
                "Evaluate different approaches and their effectiveness",
                "Create original solutions using learned concepts"
            ],
            
            "main_content": {
                "section_1": {
                    "title": "Introduction and Foundation",
                    "content": f"""This section introduces the basic concepts of {lesson_title}. 

The key principles you need to understand are:
• Core terminology and definitions
• Historical context and development
• Why this topic is important in {subject}

{pdf_text[:500] if pdf_text else 'Enhanced content would be based on the selected PDF text.'}...

These foundational concepts form the building blocks for more advanced topics."""
                },
                "section_2": {
                    "title": "Detailed Exploration",
                    "content": f"""Now let's dive deeper into the specifics of {lesson_title}.

Key areas to focus on:
• Practical applications and examples
• Common misconceptions and how to avoid them
• Step-by-step problem-solving approaches
• Connections to other {subject} topics

{additional_human_text if additional_human_text else 'This section would incorporate any specific instructions from your teacher.'}

Remember to take notes and ask questions as you work through this material."""
                },
                "section_3": {
                    "title": "Application and Practice",
                    "content": f"""The final section focuses on applying what you've learned about {lesson_title}.

Practice strategies:
• Work through example problems step by step
• Identify patterns and relationships
• Connect concepts to real-world situations
• Practice explaining concepts in your own words

This hands-on approach will help solidify your understanding and prepare you for assessments."""
                }
            },
            
            "key_concepts": [
                {
                    "term": "Primary Concept",
                    "definition": f"The main idea or principle central to understanding {lesson_title}"
                },
                {
                    "term": "Supporting Theory",
                    "definition": f"Additional theories that support and explain the core concepts in {lesson_title}"
                },
                {
                    "term": "Practical Application", 
                    "definition": "How these concepts are used in real-world situations and problem-solving"
                },
                {
                    "term": f"{subject} Connection",
                    "definition": f"How {lesson_title} relates to other topics and concepts in {subject}"
                }
            ],
            
            "examples": [
                {
                    "title": "Real-World Example",
                    "description": f"A practical example of how {lesson_title} concepts are used in everyday life, industry, or current events."
                },
                {
                    "title": "Problem-Solving Scenario",
                    "description": f"A step-by-step example showing how to apply {lesson_title} principles to solve a typical {subject} problem."
                },
                {
                    "title": "Cross-Curricular Connection",
                    "description": f"An example showing how {lesson_title} connects to other subjects like mathematics, science, or social studies."
                }
            ],
            
            "practice_questions": [
                {
                    "type": "multiple_choice",
                    "question": f"What is the most important aspect of {lesson_title}?",
                    "options": [
                        "Understanding the basic definitions",
                        "Memorizing all formulas and facts",
                        "Applying concepts to solve problems", 
                        "Learning historical background only"
                    ],
                    "correct_answer": "Applying concepts to solve problems"
                },
                {
                    "type": "short_answer",
                    "question": f"Explain in your own words what {lesson_title} means and why it's important in {subject}."
                },
                {
                    "type": "application",
                    "question": f"Describe a real-world situation where you might use the concepts from {lesson_title}."
                },
                {
                    "type": "analysis",
                    "question": f"Compare and contrast {lesson_title} with another concept you've learned in {subject}."
                },
                {
                    "type": "multiple_choice", 
                    "question": f"Which Grade {grade} student would benefit most from studying {lesson_title}?",
                    "options": [
                        "Students who struggle with basic concepts",
                        "Students preparing for advanced courses",
                        "All students regardless of their level",
                        "Only students interested in specialized careers"
                    ],
                    "correct_answer": "All students regardless of their level"
                },
                {
                    "type": "creative",
                    "question": f"Design a simple project or experiment that demonstrates the principles of {lesson_title}."
                }
            ],
            
            "summary": f"This enhanced module on {lesson_title} has provided you with a comprehensive understanding of the topic through structured content, practical examples, and interactive practice questions. The combination of PDF content and teacher guidance has created a personalized learning experience tailored for Grade {grade} {subject} students.",
            
            "additional_activities": [
                f"Create a mind map connecting {lesson_title} to other {subject} topics",
                "Research recent developments or discoveries related to this topic",
                "Teach the concepts to a family member or friend",
                f"Find three news articles that relate to {lesson_title}",
                "Design a presentation for younger students"
            ],
            
            "assessment_criteria": [
                "Understanding of core concepts and terminology",
                "Ability to apply knowledge to new situations",
                "Quality of explanations and reasoning", 
                "Creativity in problem-solving approaches",
                "Connections made to real-world examples"
            ],
            
            "estimated_time": 45 if grade >= 10 else 35,
            "difficulty_level": "medium" if grade >= 9 else "easy"
        }

    # Keep existing methods for backward compatibility
    def create_student_content_module(
        self, 
        raw_text: str, 
        grade: int, 
        subject: str, 
        lesson_title: str,
        chapter_number: Optional[int] = None
    ) -> Dict:
        """Legacy method - redirects to enhanced content creation"""
        return self.create_enhanced_educational_content(
            pdf_text=raw_text,
            additional_human_text="",
            grade=grade,
            subject=subject,
            lesson_title=lesson_title
        )

# Global instance
gemini_enhancer = GeminiContentEnhancer()
