from fastapi import Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from models import (
    Assessment, Question, QuestionType, QuestionDifficulty, BloomLevel, 
    StudentResponse, PerformanceProfile, AssignmentSetting, TestAttempt, 
    AttemptStatus, ClassStatistics, QuestionTime, Flashcard, FlashcardProgress
)
from schemas import (
    AssessmentCreate, StudentResponseCreate, AssignmentSettingCreate,
    TestAttemptCreate, QuestionRegenerateRequest, QuestionTimeCreate,
    FlashcardCreate, FlashcardProgressCreate
)
from database import get_db
import os
import google.generativeai as genai
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional

from dotenv import load_dotenv
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
else:
    print("Warning: GEMINI_API_KEY not set. Using fallback questions.")

def create_fallback_questions(num_questions: int, topic: str, bloom_level: str):
    """Create fallback questions when Gemini API is unavailable"""
    fallback_questions = []
    
    # Generic questions for any topic - removed hardcoded content
    for i in range(num_questions):
        question_types = ["mcq_single", "mcq_multiple", "numeric"]
        difficulties = ["easy", "medium", "hard"]
        
        question_type = question_types[i % len(question_types)]
        difficulty = difficulties[i % len(difficulties)]
        
        if question_type == "mcq_single":
            question = {
                "question_text": f"Question {i+1}: What is an important concept related to {topic}?",
                "type": question_type,
                "difficulty": difficulty,
                "bloom_level": bloom_level,
                "correct_answer": {"answer": "A"},
                "options": {
                    "A": f"Key concept of {topic}",
                    "B": f"Secondary aspect",
                    "C": f"Related but different topic",
                    "D": f"Unrelated concept"
                }
            }
        elif question_type == "mcq_multiple":
            question = {
                "question_text": f"Question {i+1}: Which aspects are important when studying {topic}? (Select all that apply)",
                "type": question_type,
                "difficulty": difficulty,
                "bloom_level": bloom_level,
                "correct_answer": {"answers": ["A", "C"]},
                "options": {
                    "A": f"Primary principle of {topic}",
                    "B": f"Unrelated concept",
                    "C": f"Secondary principle of {topic}",
                    "D": f"Incorrect assumption"
                }
            }
        else:  # numeric
            question = {
                "question_text": f"Question {i+1}: Provide a numerical value related to {topic} (example answer based on context):",
                "type": question_type,
                "difficulty": difficulty,
                "bloom_level": bloom_level,
                "correct_answer": {"value": 10, "tolerance": 2},
                "options": None
            }
        
        fallback_questions.append(question)
    
    return fallback_questions

async def generate_gemini_questions(topic: str, description: str, bloom_level: str, num_questions: int):
    """Generate questions using Gemini API"""
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""
        Generate {num_questions} educational questions about the topic: {topic}
        Description: {description}
        Bloom's taxonomy level: {bloom_level}
        
        Please provide questions in this exact JSON format:
        [
            {{
                "question_text": "Your question here",
                "type": "mcq_single",
                "difficulty": "easy",
                "bloom_level": "{bloom_level}",
                "correct_answer": {{"answer": "A"}},
                "options": {{"A": "option1", "B": "option2", "C": "option3", "D": "option4"}}
            }},
            {{
                "question_text": "Your question here",
                "type": "mcq_multiple",
                "difficulty": "medium",
                "bloom_level": "{bloom_level}",
                "correct_answer": {{"answers": ["A", "C"]}},
                "options": {{"A": "option1", "B": "option2", "C": "option3", "D": "option4"}}
            }},
            {{
                "question_text": "Your question here",
                "type": "numeric",
                "difficulty": "hard",
                "bloom_level": "{bloom_level}",
                "correct_answer": {{"value": 42, "tolerance": 1}},
                "options": null
            }}
        ]
        
        Rules:
        1. Mix different question types (mcq_single, mcq_multiple, numeric)
        2. For MCQ questions, provide exactly 4 options (A, B, C, D)
        3. For mcq_single, correct_answer should have "answer" key with single letter
        4. For mcq_multiple, correct_answer should have "answers" key with array of letters
        5. For numeric, correct_answer should have "value" and "tolerance" keys
        6. Difficulty should be "easy", "medium", or "hard"
        7. Return ONLY the JSON array, no other text
        """
        
        response = model.generate_content(prompt)
        content = response.text.strip()
        
        # Clean up the response to extract JSON
        if "```json" in content:
            json_start = content.find("```json") + 7
            json_end = content.find("```", json_start)
            json_content = content[json_start:json_end].strip()
        elif "```" in content:
            json_start = content.find("```") + 3
            json_end = content.find("```", json_start)
            json_content = content[json_start:json_end].strip()
        else:
            json_content = content.strip()
        
        # Try to parse JSON
        try:
            questions = json.loads(json_content)
            
            # Validate the structure
            if not isinstance(questions, list):
                raise ValueError("Response is not a list")
            
            for q in questions:
                if not all(key in q for key in ["question_text", "type", "difficulty", "bloom_level", "correct_answer"]):
                    raise ValueError("Missing required fields in question")
            
            return questions
            
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Failed to parse Gemini response: {e}")
            print(f"Raw content: {content}")
            print(f"Extracted JSON: {json_content}")
            return create_fallback_questions(num_questions, topic, bloom_level)
        
    except Exception as e:
        print(f"Error generating questions with Gemini: {e}")
        return create_fallback_questions(num_questions, topic, bloom_level)

def create_assessment_simple(app):
    @app.post("/assessment")
    async def create_assessment(
        assessment: AssessmentCreate,
        db: Session = Depends(get_db)
    ):
        try:
            # Create new assessment without authentication
            new_assessment = Assessment(
                topic=assessment.topic,
                description=assessment.description,
                bloom_level=assessment.bloom_level,
                pdf_content=assessment.pdf_content,
                teacher_id=None  # No authentication needed
            )
            
            db.add(new_assessment)
            db.commit()
            db.refresh(new_assessment)
            
            # Generate questions using Gemini or fallback
            questions_data = []
            if GEMINI_API_KEY:
                try:
                    questions_data = await generate_gemini_questions(
                        assessment.topic,
                        assessment.description, 
                        assessment.bloom_level.value,
                        assessment.num_questions
                    )
                except Exception as e:
                    print(f"Gemini API error: {e}")
                    questions_data = create_fallback_questions(
                        assessment.num_questions, 
                        assessment.topic, 
                        assessment.bloom_level.value
                    )
            else:
                questions_data = create_fallback_questions(
                    assessment.num_questions, 
                    assessment.topic, 
                    assessment.bloom_level.value
                )
            
            # Save questions to database
            for q_data in questions_data:
                question = Question(
                    assessment_id=new_assessment.id,
                    question_text=q_data["question_text"],
                    type=QuestionType(q_data["type"]),
                    difficulty=QuestionDifficulty(q_data["difficulty"]),
                    bloom_level=BloomLevel(q_data["bloom_level"]),
                    correct_answer=q_data["correct_answer"],
                    options=q_data.get("options")
                )
                db.add(question)
            
            db.commit()
            
            return JSONResponse(
                status_code=201,
                content={
                    "message": "Assessment created successfully",
                    "assessment_id": new_assessment.id,
                    "questions_count": len(questions_data)
                }
            )
        except Exception as e:
            db.rollback()
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.delete("/assessment/{assessment_id}")
    async def delete_assessment(assessment_id: int, db: Session = Depends(get_db)):
        try:
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            db.delete(assessment)
            db.commit()
            
            return JSONResponse(
                status_code=200,
                content={"message": "Assessment deleted successfully"}
            )
        except Exception as e:
            db.rollback()
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.post("/assessment/{assessment_id}/assignment-settings")
    async def create_assignment_settings(
        assessment_id: int,
        settings: AssignmentSettingCreate,
        db: Session = Depends(get_db)
    ):
        try:
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            # Validate settings
            if settings.max_attempts < 1:
                raise HTTPException(status_code=422, detail="Max attempts must be at least 1")
            
            if settings.time_limit_minutes is not None and settings.time_limit_minutes <= 0:
                raise HTTPException(status_code=422, detail="Time limit must be positive")
            
            if settings.due_date is not None and settings.due_date <= datetime.utcnow():
                raise HTTPException(status_code=422, detail="Due date must be in the future")
            
            # Check if settings already exist
            existing_settings = db.query(AssignmentSetting).filter(
                AssignmentSetting.assessment_id == assessment_id
            ).first()
            
            if existing_settings:
                # Update existing settings
                settings_dict = settings.dict(exclude_unset=True)
                for field, value in settings_dict.items():
                    setattr(existing_settings, field, value)
                existing_settings.created_at = datetime.utcnow()  # Update timestamp
                db.commit()
                db.refresh(existing_settings)
                settings_obj = existing_settings
            else:
                # Create new settings
                new_settings = AssignmentSetting(
                    assessment_id=assessment_id,
                    **settings.dict()
                )
                db.add(new_settings)
                db.commit()
                db.refresh(new_settings)
                settings_obj = new_settings
            
            return {
                "message": "Assignment settings saved successfully",
                "settings": {
                    "id": settings_obj.id,
                    "assessment_id": settings_obj.assessment_id,
                    "due_date": settings_obj.due_date.isoformat() if settings_obj.due_date else None,
                    "time_limit_minutes": settings_obj.time_limit_minutes,
                    "max_attempts": settings_obj.max_attempts,
                    "retake_allowed": settings_obj.retake_allowed,
                    "show_results_immediately": settings_obj.show_results_immediately,
                    "shuffle_questions": settings_obj.shuffle_questions,
                    "created_at": settings_obj.created_at.isoformat()
                }
            }
        except HTTPException:
            raise
        except Exception as e:
            db.rollback()
            return JSONResponse(status_code=500, content={"error": str(e)})

def list_assessments_simple(app):
    @app.get("/assessments")
    async def get_assessments(db: Session = Depends(get_db)):
        try:
            assessments = db.query(Assessment).all()
            result = []
            for assessment in assessments:
                # Get assignment settings if they exist
                settings = db.query(AssignmentSetting).filter(
                    AssignmentSetting.assessment_id == assessment.id
                ).first()
                
                result.append({
                    "id": assessment.id,
                    "topic": assessment.topic,
                    "description": assessment.description,
                    "bloom_level": assessment.bloom_level.value if hasattr(assessment.bloom_level, 'value') else assessment.bloom_level,
                    "created_at": assessment.created_at.isoformat(),
                    "questions_count": len(assessment.questions),
                    "assignment_settings": {
                        "due_date": settings.due_date.isoformat() if settings and settings.due_date else None,
                        "time_limit_minutes": settings.time_limit_minutes if settings else None,
                        "max_attempts": settings.max_attempts if settings else 1,
                        "retake_allowed": settings.retake_allowed if settings else False
                    } if settings else None
                })
            return result
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.get("/assessment/{assessment_id}")
    async def get_assessment_details(assessment_id: int, db: Session = Depends(get_db)):
        try:
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            questions = []
            for question in assessment.questions:
                questions.append({
                    "id": question.id,
                    "question_text": question.question_text,
                    "type": question.type.value if hasattr(question.type, 'value') else question.type,
                    "difficulty": question.difficulty.value if hasattr(question.difficulty, 'value') else question.difficulty,
                    "bloom_level": question.bloom_level.value if hasattr(question.bloom_level, 'value') else question.bloom_level,
                    "options": question.options
                })
            
            # Get assignment settings
            settings = db.query(AssignmentSetting).filter(
                AssignmentSetting.assessment_id == assessment_id
            ).first()
            
            return {
                "id": assessment.id,
                "topic": assessment.topic,
                "description": assessment.description,
                "bloom_level": assessment.bloom_level.value if hasattr(assessment.bloom_level, 'value') else assessment.bloom_level,
                "created_at": assessment.created_at.isoformat(),
                "questions": questions,
                "assignment_settings": {
                    "due_date": settings.due_date.isoformat() if settings and settings.due_date else None,
                    "time_limit_minutes": settings.time_limit_minutes if settings else None,
                    "max_attempts": settings.max_attempts if settings else 1,
                    "retake_allowed": settings.retake_allowed if settings else False,
                    "show_results_immediately": settings.show_results_immediately if settings else True,
                    "shuffle_questions": settings.shuffle_questions if settings else False
                } if settings else None
            }
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.post("/question/{question_id}/regenerate")
    async def regenerate_question(
        question_id: int,
        regenerate_request: QuestionRegenerateRequest,
        db: Session = Depends(get_db)
    ):
        try:
            question = db.query(Question).filter(Question.id == question_id).first()
            if not question:
                raise HTTPException(status_code=404, detail="Question not found")
            
            # Generate new question using Gemini or fallback
            new_question_data = None
            if GEMINI_API_KEY:
                try:
                    questions_data = await generate_gemini_questions(
                        regenerate_request.topic,
                        regenerate_request.description,
                        regenerate_request.bloom_level.value,
                        1
                    )
                    if questions_data:
                        new_question_data = questions_data[0]
                except Exception as e:
                    print(f"Gemini API error: {e}")
            
            if not new_question_data:
                fallback_questions = create_fallback_questions(
                    1, 
                    regenerate_request.topic, 
                    regenerate_request.bloom_level.value
                )
                new_question_data = fallback_questions[0]
            
            # Update question with new data
            question.question_text = new_question_data["question_text"]
            question.type = QuestionType(new_question_data["type"])
            question.difficulty = QuestionDifficulty(new_question_data["difficulty"])
            question.bloom_level = BloomLevel(new_question_data["bloom_level"])
            question.correct_answer = new_question_data["correct_answer"]
            question.options = new_question_data.get("options")
            
            db.commit()
            db.refresh(question)
            
            return {
                "message": "Question regenerated successfully",
                "question": {
                    "id": question.id,
                    "question_text": question.question_text,
                    "type": question.type.value,
                    "difficulty": question.difficulty.value,
                    "bloom_level": question.bloom_level.value,
                    "correct_answer": question.correct_answer,
                    "options": question.options
                }
            }
        except Exception as e:
            db.rollback()
            return JSONResponse(status_code=500, content={"error": str(e)})

def submit_student_response(app):
    @app.post("/assessment/{assessment_id}/submit-response")
    async def submit_response(
        assessment_id: int,
        response_data: Dict,
        db: Session = Depends(get_db)
    ):
        try:
            # Verify assessment exists
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            # Verify question exists
            question = db.query(Question).filter(Question.id == response_data["question_id"]).first()
            if not question:
                raise HTTPException(status_code=404, detail="Question not found")
            
            student_id = response_data.get("student_id", 1)  # Default student ID
            test_attempt_id = response_data.get("test_attempt_id")
            
            # Verify test attempt if provided
            if test_attempt_id:
                test_attempt = db.query(TestAttempt).filter(
                    TestAttempt.id == test_attempt_id,
                    TestAttempt.student_id == student_id,
                    TestAttempt.assessment_id == assessment_id
                ).first()
                if not test_attempt:
                    raise HTTPException(status_code=404, detail="Test attempt not found")
                if test_attempt.status != AttemptStatus.in_progress:
                    raise HTTPException(status_code=400, detail="Test attempt is not in progress")
            
            # Check if answer is correct
            user_answer = response_data["response"]
            correct_answer = question.correct_answer
            is_correct = False
            
            if question.type == QuestionType.mcq_single:
                is_correct = user_answer == correct_answer.get("answer")
            elif question.type == QuestionType.mcq_multiple:
                user_answers = set(user_answer.split(",")) if isinstance(user_answer, str) else set(user_answer)
                correct_answers = set(correct_answer.get("answers", []))
                is_correct = user_answers == correct_answers
            elif question.type == QuestionType.numeric:
                try:
                    user_value = float(user_answer)
                    correct_value = correct_answer.get("value", 0)
                    tolerance = correct_answer.get("tolerance", 0)
                    is_correct = abs(user_value - correct_value) <= tolerance
                except ValueError:
                    is_correct = False
            
            # Create student response
            student_response = StudentResponse(
                student_id=student_id,
                question_id=response_data["question_id"],
                test_attempt_id=test_attempt_id,
                response=user_answer,
                correct=is_correct,
                confused=response_data.get("confused", False),
                shown_at=datetime.fromisoformat(response_data["shown_at"].replace("Z", "+00:00")),
                answered_at=datetime.fromisoformat(response_data["answered_at"].replace("Z", "+00:00")),
                time_taken_sec=response_data["time_taken_sec"],
                time_by_type=response_data.get("time_by_type", {}),
                time_by_difficulty=response_data.get("time_by_difficulty", {})
            )
            
            db.add(student_response)
            db.commit()
            
            return {
                "message": "Response submitted successfully",
                "correct": is_correct,
                "correct_answer": correct_answer if not is_correct else None
            }
            
        except Exception as e:
            db.rollback()
            return JSONResponse(status_code=500, content={"error": str(e)})

def complete_assessment(app):
    @app.post("/assessment/{assessment_id}/complete")
    async def complete_assessment_endpoint(
        assessment_id: int,
        completion_data: Dict,
        db: Session = Depends(get_db)
    ):
        try:
            student_id = completion_data.get("student_id", 1)  # Default student ID
            test_attempt_id = completion_data.get("test_attempt_id")
            
            # Get test attempt if provided
            test_attempt = None
            if test_attempt_id:
                test_attempt = db.query(TestAttempt).filter(
                    TestAttempt.id == test_attempt_id,
                    TestAttempt.student_id == student_id,
                    TestAttempt.assessment_id == assessment_id
                ).first()
                if not test_attempt:
                    raise HTTPException(status_code=404, detail="Test attempt not found")
            
            # Get all responses for this assessment and student (optionally filtered by attempt)
            query = db.query(StudentResponse).join(Question).filter(
                Question.assessment_id == assessment_id,
                StudentResponse.student_id == student_id
            )
            
            if test_attempt_id:
                query = query.filter(StudentResponse.test_attempt_id == test_attempt_id)
            
            responses = query.all()
            
            if not responses:
                raise HTTPException(status_code=404, detail="No responses found for this assessment")
            
            # Calculate statistics
            total_questions = len(responses)
            correct_answers = sum(1 for r in responses if r.correct)
            incorrect_answers = total_questions - correct_answers
            
            # Calculate score as percentage
            score_percentage = (correct_answers / total_questions) * 100 if total_questions > 0 else 0
            
            # Calculate total time from per-question times if available, otherwise fallback to response times
            total_time = 0
            if test_attempt and test_attempt.per_question_times:
                # Sum all per-question times
                total_time = sum(test_attempt.per_question_times.values())
            else:
                # Fallback to response times
                total_time = sum(r.time_taken_sec for r in responses)
            
            avg_time = total_time / total_questions if total_questions > 0 else 0
            
            # Calculate weak areas by bloom level and difficulty
            weak_areas = {}
            bloom_stats = {}
            difficulty_stats = {}
            
            for response in responses:
                question = response.question
                bloom_level = question.bloom_level.value if hasattr(question.bloom_level, 'value') else question.bloom_level
                difficulty = question.difficulty.value if hasattr(question.difficulty, 'value') else question.difficulty
                
                # Bloom level stats
                if bloom_level not in bloom_stats:
                    bloom_stats[bloom_level] = {"correct": 0, "total": 0}
                bloom_stats[bloom_level]["total"] += 1
                if response.correct:
                    bloom_stats[bloom_level]["correct"] += 1
                
                # Difficulty stats
                if difficulty not in difficulty_stats:
                    difficulty_stats[difficulty] = {"correct": 0, "total": 0}
                difficulty_stats[difficulty]["total"] += 1
                if response.correct:
                    difficulty_stats[difficulty]["correct"] += 1
            
            # Identify weak areas (less than 60% correct)
            for bloom_level, stats in bloom_stats.items():
                accuracy = stats["correct"] / stats["total"] if stats["total"] > 0 else 0
                if accuracy < 0.6:
                    weak_areas[bloom_level] = {
                        "incorrect_count": stats["total"] - stats["correct"],
                        "accuracy": round(accuracy * 100, 1)
                    }
            
            # Add difficulty-based weak areas
            for difficulty, stats in difficulty_stats.items():
                accuracy = stats["correct"] / stats["total"] if stats["total"] > 0 else 0
                if accuracy < 0.6:
                    weak_areas[f"{difficulty}_difficulty"] = {
                        "incorrect_count": stats["total"] - stats["correct"],
                        "accuracy": round(accuracy * 100, 1)
                    }
            
            # Update test attempt if exists
            if test_attempt:
                test_attempt.status = AttemptStatus.completed
                test_attempt.completed_at = datetime.utcnow()
                test_attempt.total_score = round(score_percentage, 2)  # Store as percentage
                test_attempt.max_possible_score = 100.0  # Max score is always 100%
                test_attempt.time_spent_seconds = total_time
                db.commit()
            
            # Create performance profile
            performance_profile = PerformanceProfile(
                student_id=student_id,
                assessment_id=assessment_id,
                test_attempt_id=test_attempt_id,
                total_correct=correct_answers,
                total_incorrect=incorrect_answers,
                avg_time_per_question=avg_time,
                weak_areas=weak_areas,
                started_at=min(r.shown_at for r in responses),
                completed_at=max(r.answered_at for r in responses),
                duration_seconds=total_time
            )
            
            db.add(performance_profile)
            db.commit()
            
            # Update class statistics
            await update_class_statistics(assessment_id, db)
            
            return {
                "message": "Assessment completed successfully",
                "performance": {
                    "total_questions": total_questions,
                    "correct_answers": correct_answers,
                    "incorrect_answers": incorrect_answers,
                    "score_percentage": round(score_percentage, 2),
                    "accuracy_percentage": round(score_percentage, 2),  # Kept for backward compatibility
                    "grade": "A" if score_percentage >= 90 else "B" if score_percentage >= 80 else "C" if score_percentage >= 70 else "D" if score_percentage >= 60 else "F",
                    "total_time_seconds": total_time,
                    "average_time_per_question": round(avg_time, 2),
                    "weak_areas": weak_areas,
                    "bloom_level_stats": bloom_stats,
                    "difficulty_stats": difficulty_stats,
                    "test_attempt_id": test_attempt_id,
                    "pass_status": "PASS" if score_percentage >= 60 else "FAIL"
                }
            }
            
        except Exception as e:
            db.rollback()
            return JSONResponse(status_code=500, content={"error": str(e)})

async def update_class_statistics(assessment_id: int, db: Session):
    """Update class statistics for an assessment"""
    try:
        # Get all completed performance profiles for this assessment
        profiles = db.query(PerformanceProfile).filter(
            PerformanceProfile.assessment_id == assessment_id
        ).all()
        
        if not profiles:
            return
        
        total_students = len(profiles)
        completed_students = total_students
        
        # Calculate average score and pass rate
        total_correct = sum(p.total_correct for p in profiles)
        total_questions = sum(p.total_correct + p.total_incorrect for p in profiles)
        average_score = (total_correct / total_questions * 100) if total_questions > 0 else 0
        
        # Calculate pass rate (assuming 60% is passing)
        passing_students = sum(1 for p in profiles if (p.total_correct / (p.total_correct + p.total_incorrect)) >= 0.6)
        pass_rate = (passing_students / total_students * 100) if total_students > 0 else 0
        
        # Calculate average time
        average_time_seconds = sum(p.duration_seconds for p in profiles) / total_students
        
        # Calculate difficulty and bloom level statistics
        difficulty_stats = {}
        bloom_level_stats = {}
        question_stats = {}
        
        # Get all responses for this assessment
        responses = db.query(StudentResponse).join(Question).filter(
            Question.assessment_id == assessment_id
        ).all()
        
        for response in responses:
            question = response.question
            
            # Difficulty stats
            difficulty = question.difficulty.value if hasattr(question.difficulty, 'value') else question.difficulty
            if difficulty not in difficulty_stats:
                difficulty_stats[difficulty] = {"correct": 0, "total": 0}
            difficulty_stats[difficulty]["total"] += 1
            if response.correct:
                difficulty_stats[difficulty]["correct"] += 1
            
            # Bloom level stats
            bloom_level = question.bloom_level.value if hasattr(question.bloom_level, 'value') else question.bloom_level
            if bloom_level not in bloom_level_stats:
                bloom_level_stats[bloom_level] = {"correct": 0, "total": 0}
            bloom_level_stats[bloom_level]["total"] += 1
            if response.correct:
                bloom_level_stats[bloom_level]["correct"] += 1
            
            # Question stats
            q_id = str(question.id)
            if q_id not in question_stats:
                question_stats[q_id] = {
                    "question_text": question.question_text,
                    "correct": 0,
                    "total": 0,
                    "average_time": 0
                }
            question_stats[q_id]["total"] += 1
            if response.correct:
                question_stats[q_id]["correct"] += 1
        
        # Calculate average time per question
        for q_id in question_stats:
            q_responses = [r for r in responses if str(r.question.id) == q_id]
            if q_responses:
                question_stats[q_id]["average_time"] = sum(r.time_taken_sec for r in q_responses) / len(q_responses)
        
        # Update or create class statistics
        existing_stats = db.query(ClassStatistics).filter(
            ClassStatistics.assessment_id == assessment_id
        ).first()
        
        if existing_stats:
            existing_stats.total_students = total_students
            existing_stats.completed_students = completed_students
            existing_stats.average_score = average_score
            existing_stats.pass_rate = pass_rate
            existing_stats.average_time_seconds = average_time_seconds
            existing_stats.difficulty_stats = difficulty_stats
            existing_stats.bloom_level_stats = bloom_level_stats
            existing_stats.question_stats = question_stats
            existing_stats.generated_at = datetime.utcnow()
        else:
            class_stats = ClassStatistics(
                assessment_id=assessment_id,
                total_students=total_students,
                completed_students=completed_students,
                average_score=average_score,
                pass_rate=pass_rate,
                average_time_seconds=average_time_seconds,
                difficulty_stats=difficulty_stats,
                bloom_level_stats=bloom_level_stats,
                question_stats=question_stats
            )
            db.add(class_stats)
        
        db.commit()
        
    except Exception as e:
        print(f"Error updating class statistics: {e}")
        db.rollback()

def get_student_statistics(app):
    @app.get("/student/{student_id}/statistics")
    async def get_statistics(student_id: int, db: Session = Depends(get_db)):
        try:
            # Get all performance profiles for the student
            profiles = db.query(PerformanceProfile).filter(
                PerformanceProfile.student_id == student_id
            ).all()
            
            if not profiles:
                return {
                    "message": "No assessment history found",
                    "statistics": {
                        "total_assessments": 0,
                        "average_accuracy": 0,
                        "total_time_spent": 0,
                        "assessments": []
                    }
                }
            
            total_assessments = len(profiles)
            total_correct = sum(p.total_correct for p in profiles)
            total_questions = sum(p.total_correct + p.total_incorrect for p in profiles)
            average_accuracy = (total_correct / total_questions * 100) if total_questions > 0 else 0
            total_time_spent = sum(p.duration_seconds for p in profiles)
            
            # Get detailed assessment results
            assessment_results = []
            for profile in profiles:
                assessment = db.query(Assessment).filter(Assessment.id == profile.assessment_id).first()
                if assessment:
                    assessment_results.append({
                        "assessment_id": assessment.id,
                        "topic": assessment.topic,
                        "completed_at": profile.completed_at.isoformat(),
                        "accuracy": round((profile.total_correct / (profile.total_correct + profile.total_incorrect)) * 100, 2),
                        "time_taken": profile.duration_seconds,
                        "weak_areas": profile.weak_areas
                    })
            
            return {
                "statistics": {
                    "total_assessments": total_assessments,
                    "average_accuracy": round(average_accuracy, 2),
                    "total_time_spent": total_time_spent,
                    "assessments": assessment_results
                }
            }
            
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

def student_performance_endpoints(app):
    @app.post("/assessment/{assessment_id}/start-attempt")
    async def start_test_attempt(
        assessment_id: int,
        student_id: int = 1,  # Default for now, will be from auth later
        db: Session = Depends(get_db)
    ):
        try:
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            # Get assignment settings
            settings = db.query(AssignmentSetting).filter(
                AssignmentSetting.assessment_id == assessment_id
            ).first()
            
            # Check if due date has passed
            if settings and settings.due_date and datetime.utcnow() > settings.due_date:
                raise HTTPException(status_code=400, detail="Assessment due date has passed")
            
            # Check existing attempts
            existing_attempts = db.query(TestAttempt).filter(
                TestAttempt.assessment_id == assessment_id,
                TestAttempt.student_id == student_id
            ).all()
            
            max_attempts = settings.max_attempts if settings else 1
            
            # Check if student has exceeded max attempts
            completed_attempts = [a for a in existing_attempts if a.status == AttemptStatus.completed]
            if len(completed_attempts) >= max_attempts and not (settings and settings.retake_allowed):
                raise HTTPException(
                    status_code=400, 
                    detail=f"Maximum attempts ({max_attempts}) exceeded"
                )
            
            # Check for existing in-progress attempt
            in_progress = [a for a in existing_attempts if a.status == AttemptStatus.in_progress]
            if in_progress:
                return {
                    "message": "Existing attempt found",
                    "attempt": {
                        "id": in_progress[0].id,
                        "attempt_number": in_progress[0].attempt_number,
                        "started_at": in_progress[0].started_at.isoformat(),
                        "status": in_progress[0].status.value
                    }
                }
            
            # Create new attempt
            attempt_number = len(existing_attempts) + 1
            new_attempt = TestAttempt(
                student_id=student_id,
                assessment_id=assessment_id,
                attempt_number=attempt_number,
                status=AttemptStatus.in_progress
            )
            
            db.add(new_attempt)
            db.commit()
            db.refresh(new_attempt)
            
            return {
                "message": "Test attempt started successfully",
                "attempt": {
                    "id": new_attempt.id,
                    "attempt_number": new_attempt.attempt_number,
                    "started_at": new_attempt.started_at.isoformat(),
                    "status": new_attempt.status.value,
                    "time_limit_minutes": settings.time_limit_minutes if settings else None
                }
            }
        except Exception as e:
            db.rollback()
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.get("/student/{student_id}/attempts/{assessment_id}")
    async def get_student_attempts(
        student_id: int,
        assessment_id: int,
        db: Session = Depends(get_db)
    ):
        try:
            attempts = db.query(TestAttempt).filter(
                TestAttempt.student_id == student_id,
                TestAttempt.assessment_id == assessment_id
            ).order_by(desc(TestAttempt.started_at)).all()
            
            result = []
            for attempt in attempts:
                result.append({
                    "id": attempt.id,
                    "attempt_number": attempt.attempt_number,
                    "status": attempt.status.value,
                    "started_at": attempt.started_at.isoformat(),
                    "completed_at": attempt.completed_at.isoformat() if attempt.completed_at else None,
                    "total_score": attempt.total_score,
                    "max_possible_score": attempt.max_possible_score,
                    "time_spent_seconds": attempt.time_spent_seconds
                })
            
            return {
                "assessment_id": assessment_id,
                "student_id": student_id,
                "attempts": result
            }
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.get("/student/{student_id}/assessment/{assessment_id}/performance")
    async def get_student_assessment_performance(
        student_id: int, 
        assessment_id: int, 
        db: Session = Depends(get_db)
    ):
        """Get detailed performance data for a specific student and assessment"""
        try:
            # Get all attempts for this student and assessment
            attempts = db.query(TestAttempt).filter(
                TestAttempt.student_id == student_id,
                TestAttempt.assessment_id == assessment_id
            ).order_by(TestAttempt.started_at).all()
            
            # Get assignment settings
            settings = db.query(AssignmentSetting).filter(
                AssignmentSetting.assessment_id == assessment_id
            ).first()
            
            # Get assessment info
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            # Calculate performance metrics
            total_attempts = len(attempts)
            completed_attempts = [a for a in attempts if a.status == AttemptStatus.completed]
            in_progress_attempts = [a for a in attempts if a.status == AttemptStatus.in_progress]
            
            # Calculate scores and improvement
            scores = [a.total_score for a in completed_attempts if a.total_score is not None]
            best_score = max(scores) if scores else 0
            average_score = sum(scores) / len(scores) if scores else 0
            latest_score = scores[-1] if scores else 0
            
            # Calculate improvement trend
            improvement_trend = 'stable'
            if len(scores) >= 2:
                if scores[-1] > scores[0]:
                    improvement_trend = 'improving'
                elif scores[-1] < scores[0]:
                    improvement_trend = 'declining'
            
            # Check if student can take more attempts
            max_attempts = settings.max_attempts if settings else 1
            remaining_attempts = max(0, max_attempts - total_attempts) if max_attempts > 0 else float('inf')
            can_attempt = remaining_attempts > 0 or (settings and settings.retake_allowed)
            
            # Check due date
            due_date_passed = False
            if settings and settings.due_date:
                due_date_passed = datetime.utcnow() > settings.due_date
            
            # Get performance profiles for detailed analysis
            performance_profiles = db.query(PerformanceProfile).filter(
                PerformanceProfile.student_id == student_id,
                PerformanceProfile.assessment_id == assessment_id
            ).all()
            
            weak_areas = {}
            total_time_spent = 0
            for profile in performance_profiles:
                total_time_spent += profile.duration_seconds
                for area, count in profile.weak_areas.items():
                    weak_areas[area] = weak_areas.get(area, 0) + count
            
            # Format attempt history
            attempt_history = []
            for attempt in attempts:
                attempt_data = {
                    "id": attempt.id,
                    "attempt_number": attempt.attempt_number,
                    "status": attempt.status.value,
                    "started_at": attempt.started_at.isoformat(),
                    "completed_at": attempt.completed_at.isoformat() if attempt.completed_at else None,
                    "total_score": attempt.total_score,
                    "max_possible_score": attempt.max_possible_score,
                    "time_spent_seconds": attempt.time_spent_seconds,
                    "percentage_score": round((attempt.total_score / attempt.max_possible_score * 100), 2) if attempt.total_score and attempt.max_possible_score else None
                }
                attempt_history.append(attempt_data)
            
            return {
                "student_id": student_id,
                "assessment_id": assessment_id,
                "assessment_topic": assessment.topic,
                "performance_summary": {
                    "total_attempts": total_attempts,
                    "completed_attempts": len(completed_attempts),
                    "in_progress_attempts": len(in_progress_attempts),
                    "best_score": best_score,
                    "average_score": round(average_score, 2),
                    "latest_score": latest_score,
                    "improvement_trend": improvement_trend,
                    "total_time_spent_seconds": total_time_spent,
                    "weak_areas": weak_areas
                },
                "attempt_control": {
                    "max_attempts": max_attempts,
                    "remaining_attempts": remaining_attempts if remaining_attempts != float('inf') else -1,
                    "can_attempt": can_attempt and not due_date_passed,
                    "due_date_passed": due_date_passed,
                    "retake_allowed": settings.retake_allowed if settings else False
                },
                "attempt_history": attempt_history,
                "assignment_settings": {
                    "due_date": settings.due_date.isoformat() if settings and settings.due_date else None,
                    "time_limit_minutes": settings.time_limit_minutes if settings else None,
                    "max_attempts": settings.max_attempts if settings else 1,
                    "retake_allowed": settings.retake_allowed if settings else False,
                    "show_results_immediately": settings.show_results_immediately if settings else True
                } if settings else None
            }
            
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.post("/assessment/{assessment_id}/complete-attempt")
    async def complete_test_attempt(
        assessment_id: int,
        attempt_id: int,
        student_id: int = 1,  # Default for now
        db: Session = Depends(get_db)
    ):
        """Complete a test attempt and update scores with full analytics"""
        try:
            # Get the attempt
            attempt = db.query(TestAttempt).filter(
                TestAttempt.id == attempt_id,
                TestAttempt.student_id == student_id,
                TestAttempt.assessment_id == assessment_id
            ).first()
            
            if not attempt:
                raise HTTPException(status_code=404, detail="Test attempt not found")
            
            if attempt.status == AttemptStatus.completed:
                return {"message": "Attempt already completed", "attempt_id": attempt_id}
            
            # Get all responses for this attempt
            responses = db.query(StudentResponse).filter(
                StudentResponse.test_attempt_id == attempt_id
            ).all()
            
            if not responses:
                raise HTTPException(status_code=404, detail="No responses found for this attempt")
            
            # Calculate statistics
            total_questions = len(responses)
            correct_answers = sum(1 for r in responses if r.correct)
            incorrect_answers = total_questions - correct_answers
            
            # Calculate score as percentage
            score_percentage = (correct_answers / total_questions) * 100 if total_questions > 0 else 0
            
            # Calculate total time from per-question times if available, otherwise fallback to response times
            total_time = 0
            if attempt.per_question_times:
                # Sum all per-question times
                total_time = sum(attempt.per_question_times.values())
            else:
                # Fallback to response times
                total_time = sum(r.time_taken_sec for r in responses)
            
            avg_time = total_time / total_questions if total_questions > 0 else 0
            
            # Calculate weak areas by bloom level and difficulty
            weak_areas = {}
            bloom_stats = {}
            difficulty_stats = {}
            
            for response in responses:
                question = response.question
                bloom_level = question.bloom_level.value if hasattr(question.bloom_level, 'value') else question.bloom_level
                difficulty = question.difficulty.value if hasattr(question.difficulty, 'value') else question.difficulty
                
                # Bloom level stats
                if bloom_level not in bloom_stats:
                    bloom_stats[bloom_level] = {"correct": 0, "total": 0}
                bloom_stats[bloom_level]["total"] += 1
                if response.correct:
                    bloom_stats[bloom_level]["correct"] += 1
                
                # Difficulty stats
                if difficulty not in difficulty_stats:
                    difficulty_stats[difficulty] = {"correct": 0, "total": 0}
                difficulty_stats[difficulty]["total"] += 1
                if response.correct:
                    difficulty_stats[difficulty]["correct"] += 1
            
            # Identify weak areas (less than 60% correct)
            for bloom_level, stats in bloom_stats.items():
                accuracy = stats["correct"] / stats["total"] if stats["total"] > 0 else 0
                if accuracy < 0.6:
                    weak_areas[bloom_level] = {
                        "incorrect_count": stats["total"] - stats["correct"],
                        "accuracy": round(accuracy * 100, 1)
                    }
            
            # Add difficulty-based weak areas
            for difficulty, stats in difficulty_stats.items():
                accuracy = stats["correct"] / stats["total"] if stats["total"] > 0 else 0
                if accuracy < 0.6:
                    weak_areas[f"{difficulty}_difficulty"] = {
                        "incorrect_count": stats["total"] - stats["correct"],
                        "accuracy": round(accuracy * 100, 1)
                    }
            
            # Update test attempt
            attempt.status = AttemptStatus.completed
            attempt.completed_at = datetime.utcnow()
            attempt.total_score = round(score_percentage, 2)  # Store as percentage
            attempt.max_possible_score = 100.0  # Max score is always 100%
            attempt.time_spent_seconds = total_time
            
            # Create performance profile
            performance_profile = PerformanceProfile(
                student_id=student_id,
                assessment_id=assessment_id,
                test_attempt_id=attempt_id,
                total_correct=correct_answers,
                total_incorrect=incorrect_answers,
                avg_time_per_question=avg_time,
                weak_areas=weak_areas,
                started_at=min(r.shown_at for r in responses) if responses else attempt.started_at,
                completed_at=max(r.answered_at for r in responses) if responses else datetime.utcnow(),
                duration_seconds=total_time
            )
            
            db.add(performance_profile)
            db.commit()
            
            # Update class statistics
            await update_class_statistics(assessment_id, db)
            
            return {
                "message": "Test attempt completed successfully",
                "attempt_id": attempt_id,
                "performance": {
                    "total_questions": total_questions,
                    "correct_answers": correct_answers,
                    "incorrect_answers": incorrect_answers,
                    "score_percentage": round(score_percentage, 2),
                    "accuracy_percentage": round(score_percentage, 2),
                    "grade": "A" if score_percentage >= 90 else "B" if score_percentage >= 80 else "C" if score_percentage >= 70 else "D" if score_percentage >= 60 else "F",
                    "total_time_seconds": total_time,
                    "average_time_per_question": round(avg_time, 2),
                    "weak_areas": weak_areas,
                    "bloom_level_stats": bloom_stats,
                    "difficulty_stats": difficulty_stats,
                    "pass_status": "PASS" if score_percentage >= 60 else "FAIL"
                }
            }
            
        except Exception as e:
            db.rollback()
            print(f"Error completing attempt: {e}")
            import traceback
            traceback.print_exc()
            return JSONResponse(status_code=500, content={"error": str(e)})

def get_statistics_endpoints(app):
    @app.get("/assessment/{assessment_id}/statistics")
    async def get_assessment_statistics(assessment_id: int, db: Session = Depends(get_db)):
        try:
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            # Get class statistics
            class_stats = db.query(ClassStatistics).filter(
                ClassStatistics.assessment_id == assessment_id
            ).first()
            
            if not class_stats:
                # Generate statistics if not available
                await update_class_statistics(assessment_id, db)
                class_stats = db.query(ClassStatistics).filter(
                    ClassStatistics.assessment_id == assessment_id
                ).first()
            
            if not class_stats:
                return {
                    "message": "No statistics available yet",
                    "assessment_id": assessment_id,
                    "statistics": None
                }
            
            return {
                "assessment_id": assessment_id,
                "assessment_title": assessment.topic,
                "statistics": {
                    "total_students": class_stats.total_students,
                    "completed_students": class_stats.completed_students,
                    "average_score": round(class_stats.average_score, 2),
                    "pass_rate": round(class_stats.pass_rate, 2),
                    "average_time_seconds": round(class_stats.average_time_seconds, 2),
                    "difficulty_breakdown": class_stats.difficulty_stats,
                    "bloom_level_breakdown": class_stats.bloom_level_stats,
                    "question_performance": class_stats.question_stats,
                    "generated_at": class_stats.generated_at.isoformat()
                }
            }
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.get("/class-statistics")
    async def get_class_statistics(db: Session = Depends(get_db)):
        try:
            # Get all assessments with their statistics
            assessments = db.query(Assessment).all()
            
            overall_stats = {
                "total_assessments": len(assessments),
                "total_students_enrolled": 0,
                "total_assessments_completed": 0,
                "overall_average_score": 0,
                "overall_pass_rate": 0,
                "assessments": []
            }
            
            total_scores = []
            total_pass_count = 0
            total_student_count = 0
            
            for assessment in assessments:
                class_stats = db.query(ClassStatistics).filter(
                    ClassStatistics.assessment_id == assessment.id
                ).first()
                
                if class_stats:
                    assessment_data = {
                        "assessment_id": assessment.id,
                        "topic": assessment.topic,
                        "students_completed": class_stats.completed_students,
                        "average_score": round(class_stats.average_score, 2),
                        "pass_rate": round(class_stats.pass_rate, 2),
                        "created_at": assessment.created_at.isoformat()
                    }
                    
                    overall_stats["assessments"].append(assessment_data)
                    
                    # Add to overall calculations
                    if class_stats.completed_students > 0:
                        total_scores.append(class_stats.average_score)
                        total_pass_count += (class_stats.pass_rate / 100) * class_stats.completed_students
                        total_student_count += class_stats.completed_students
                        overall_stats["total_assessments_completed"] += 1
            
            # Calculate overall averages
            if total_scores:
                overall_stats["overall_average_score"] = round(sum(total_scores) / len(total_scores), 2)
            
            if total_student_count > 0:
                overall_stats["overall_pass_rate"] = round((total_pass_count / total_student_count) * 100, 2)
                overall_stats["total_students_enrolled"] = total_student_count
            
            return overall_stats
            
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.get("/student/{student_id}/performance-report")
    async def get_student_performance_report(student_id: int, db: Session = Depends(get_db)):
        try:
            # Get all performance profiles for the student
            profiles = db.query(PerformanceProfile).filter(
                PerformanceProfile.student_id == student_id
            ).order_by(desc(PerformanceProfile.completed_at)).all()
            
            if not profiles:
                return {
                    "message": "No performance data found",
                    "student_id": student_id,
                    "report": {
                        "total_assessments": 0,
                        "average_accuracy": 0,
                        "total_time_spent": 0,
                        "improvement_trend": [],
                        "weak_areas_summary": {},
                        "assessments": []
                    }
                }
            
            # Calculate summary statistics
            total_assessments = len(profiles)
            total_correct = sum(p.total_correct for p in profiles)
            total_questions = sum(p.total_correct + p.total_incorrect for p in profiles)
            average_accuracy = (total_correct / total_questions * 100) if total_questions > 0 else 0
            total_time_spent = sum(p.duration_seconds for p in profiles)
            
            # Calculate improvement trend (last 5 assessments)
            recent_profiles = profiles[:5]
            improvement_trend = []
            for profile in reversed(recent_profiles):
                assessment = db.query(Assessment).filter(Assessment.id == profile.assessment_id).first()
                accuracy = (profile.total_correct / (profile.total_correct + profile.total_incorrect)) * 100
                improvement_trend.append({
                    "assessment_id": profile.assessment_id,
                    "topic": assessment.topic if assessment else "Unknown",
                    "accuracy": round(accuracy, 2),
                    "completed_at": profile.completed_at.isoformat()
                })
            
            # Aggregate weak areas
            weak_areas_summary = {}
            for profile in profiles:
                for area, count in profile.weak_areas.items():
                    if area not in weak_areas_summary:
                        weak_areas_summary[area] = 0
                    weak_areas_summary[area] += count
            
            # Detailed assessment results
            assessment_results = []
            for profile in profiles:
                assessment = db.query(Assessment).filter(Assessment.id == profile.assessment_id).first()
                if assessment:
                    # Get test attempt info if available
                    attempt_info = None
                    if profile.test_attempt_id:
                        attempt = db.query(TestAttempt).filter(TestAttempt.id == profile.test_attempt_id).first()
                        if attempt:
                            attempt_info = {
                                "attempt_number": attempt.attempt_number,
                                "total_score": attempt.total_score,
                                "max_possible_score": attempt.max_possible_score
                            }
                    
                    assessment_results.append({
                        "assessment_id": assessment.id,
                        "topic": assessment.topic,
                        "bloom_level": assessment.bloom_level.value if hasattr(assessment.bloom_level, 'value') else assessment.bloom_level,
                        "completed_at": profile.completed_at.isoformat(),
                        "accuracy": round((profile.total_correct / (profile.total_correct + profile.total_incorrect)) * 100, 2),
                        "time_taken_seconds": profile.duration_seconds,
                        "weak_areas": profile.weak_areas,
                        "attempt_info": attempt_info
                    })
            
            return {
                "student_id": student_id,
                "report": {
                    "total_assessments": total_assessments,
                    "average_accuracy": round(average_accuracy, 2),
                    "total_time_spent": total_time_spent,
                    "improvement_trend": improvement_trend,
                    "weak_areas_summary": weak_areas_summary,
                    "assessments": assessment_results
                }
            }
            
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

    @app.get("/assessment/{assessment_id}/teacher-view")
    async def get_assessment_with_answers(assessment_id: int, db: Session = Depends(get_db)):
        """Teacher-only endpoint to view assessment with correct answers"""
        try:
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            questions = []
            for question in assessment.questions:
                questions.append({
                    "id": question.id,
                    "question_text": question.question_text,
                    "type": question.type.value if hasattr(question.type, 'value') else question.type,
                    "difficulty": question.difficulty.value if hasattr(question.difficulty, 'value') else question.difficulty,
                    "bloom_level": question.bloom_level.value if hasattr(question.bloom_level, 'value') else question.bloom_level,
                    "options": question.options,
                    "correct_answer": question.correct_answer  # Include correct answer for teachers
                })
            
            # Get assignment settings
            settings = db.query(AssignmentSetting).filter(
                AssignmentSetting.assessment_id == assessment_id
            ).first()
            
            return {
                "id": assessment.id,
                "topic": assessment.topic,
                "description": assessment.description,
                "bloom_level": assessment.bloom_level.value if hasattr(assessment.bloom_level, 'value') else assessment.bloom_level,
                "created_at": assessment.created_at.isoformat(),
                "questions": questions,
                "assignment_settings": {
                    "due_date": settings.due_date.isoformat() if settings and settings.due_date else None,
                    "time_limit_minutes": settings.time_limit_minutes if settings else None,
                    "max_attempts": settings.max_attempts if settings else 1,
                    "retake_allowed": settings.retake_allowed if settings else False,
                    "show_results_immediately": settings.show_results_immediately if settings else True,
                    "shuffle_questions": settings.shuffle_questions if settings else False
                } if settings else None
            }
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

def create_flashcards(app):
    @app.post("/assessment/{assessment_id}/flashcards")
    async def create_assessment_flashcards(
        assessment_id: int,
        db: Session = Depends(get_db)
    ):
        """Generate flashcards for an assessment with knowledge content and example questions"""
        try:
            # Verify assessment exists
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            # Generate flashcards using Gemini API
            flashcards_data = []
            
            if GEMINI_API_KEY:
                try:
                    model = genai.GenerativeModel('gemini-1.5-flash')
                    
                    # Create prompt for generating flashcards
                    prompt = f"""Create 5 comprehensive educational flashcards for the topic: {assessment.topic}
                    Description: {assessment.description}
                    Bloom Level: {assessment.bloom_level}
                    
                    For each flashcard, provide:
                    1. A concise title (5-8 words)
                    2. EXTENSIVE knowledge content explaining key concepts (minimum 500-600 characters, 4-5 detailed paragraphs with examples, explanations, and practical applications)
                    3. Exactly 2 example questions that test understanding of the concepts
                    
                    The knowledge content must be comprehensive and include:
                    - Clear definitions and explanations
                    - Real-world examples and applications
                    - Step-by-step processes where applicable
                    - Important formulas, principles, or theories
                    - Common misconceptions and clarifications
                    - Connections to related concepts
                    
                    Format as JSON array:
                    [
                        {{
                            "title": "Flashcard Title",
                            "knowledge_content": "COMPREHENSIVE detailed explanation of concepts with multiple paragraphs, examples, applications, and thorough coverage of the topic. This should be at least 500-600 characters long and provide deep understanding of the subject matter...",
                            "example_questions": [
                                {{
                                    "question": "Question text?",
                                    "type": "mcq_single",
                                    "options": {{"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}},
                                    "correct_answer": {{"answer": "A"}},
                                    "explanation": "Why this is correct..."
                                }},
                                {{
                                    "question": "Another question?",
                                    "type": "mcq_single",
                                    "options": {{"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}},
                                    "correct_answer": {{"answer": "B"}},
                                    "explanation": "Why this is correct..."
                                }}
                            ]
                        }}
                    ]
                    
                    Make sure each flashcard focuses on different aspects of {assessment.topic} and provides substantial educational value."""
                    
                    response = model.generate_content(prompt)
                    
                    # Parse the JSON response
                    import re
                    json_match = re.search(r'\[.*\]', response.text, re.DOTALL)
                    if json_match:
                        flashcards_data = json.loads(json_match.group())
                    else:
                        # Fallback if JSON parsing fails
                        flashcards_data = create_fallback_flashcards(assessment.topic)
                        
                except Exception as e:
                    print(f"Error generating flashcards with Gemini: {e}")
                    flashcards_data = create_fallback_flashcards(assessment.topic)
            else:
                flashcards_data = create_fallback_flashcards(assessment.topic)
            
            # Save flashcards to database
            saved_flashcards = []
            for flashcard_data in flashcards_data:
                flashcard = Flashcard(
                    assessment_id=assessment_id,
                    title=flashcard_data["title"],
                    knowledge_content=flashcard_data["knowledge_content"],
                    example_questions=flashcard_data["example_questions"]
                )
                db.add(flashcard)
                db.flush()
                saved_flashcards.append({
                    "id": flashcard.id,
                    "title": flashcard.title,
                    "knowledge_content": flashcard.knowledge_content,
                    "example_questions": flashcard.example_questions
                })
            
            db.commit()
            
            return {
                "message": f"Created {len(saved_flashcards)} flashcards",
                "flashcards": saved_flashcards
            }
            
        except Exception as e:
            db.rollback()
            return JSONResponse(status_code=500, content={"error": str(e)})


def create_fallback_flashcards(topic: str):
    """Create fallback flashcards when Gemini API is unavailable"""
    return [
        {
            "title": f"Introduction to {topic}",
            "knowledge_content": f"""This flashcard provides a comprehensive introduction to the fundamental concepts of {topic}. Understanding these basics is absolutely essential for building more advanced knowledge in this subject area. The key principles, definitions, and core theories form the foundation for all subsequent learning and practical applications.

{topic} encompasses several important aspects that students must master. The theoretical framework provides the conceptual understanding, while practical applications demonstrate real-world relevance. Historical development shows how the field has evolved, and current trends indicate future directions.

Key characteristics include systematic approaches, evidence-based methodologies, and logical reasoning processes. Students should focus on understanding underlying principles rather than memorizing isolated facts. The interconnected nature of concepts means that mastery of fundamentals enables deeper comprehension of advanced topics.

Common applications span multiple domains, from academic research to professional practice. Problem-solving strategies involve breaking down complex issues into manageable components, applying relevant theories, and synthesizing solutions. Critical thinking skills developed through studying {topic} transfer to many other areas of learning and work.""",
            "example_questions": [
                {
                    "question": f"What is the most fundamental principle underlying {topic}?",
                    "type": "mcq_single",
                    "options": {"A": "Systematic methodology", "B": "Memorization of facts", "C": "Random exploration", "D": "Intuitive guessing"},
                    "correct_answer": {"answer": "A"},
                    "explanation": "Systematic methodology forms the foundation of any academic discipline, providing structured approaches to understanding and problem-solving."
                },
                {
                    "question": f"How does {topic} contribute to critical thinking development?",
                    "type": "mcq_single", 
                    "options": {"A": "By providing simple answers", "B": "Through analysis and synthesis", "C": "By avoiding complexity", "D": "Through passive absorption"},
                    "correct_answer": {"answer": "B"},
                    "explanation": "Critical thinking develops through active analysis of information and synthesis of multiple perspectives, which are core components of academic study."
                }
            ]
        },
        {
            "title": f"Core Principles of {topic}",
            "knowledge_content": f"""The core principles of {topic} represent the fundamental building blocks that define this field of study. These principles have been developed and refined through decades of research, practical application, and scholarly discourse. Understanding these core concepts is crucial for anyone seeking to develop expertise in this area.

The first principle involves establishing clear definitions and boundaries. Without precise terminology and well-defined scope, meaningful discussion and analysis become impossible. This principle emphasizes the importance of clarity in communication and thinking about complex subjects.

The second principle focuses on evidence-based reasoning and logical argumentation. All conclusions and assertions must be supported by credible evidence, whether empirical data, logical proof, or established theory. This principle guards against unfounded speculation and ensures reliability of knowledge claims.

The third principle emphasizes systematic investigation and methodical approaches. Rather than relying on casual observation or intuition, {topic} requires structured methods for gathering information, testing hypotheses, and drawing conclusions. This systematic approach enables reproducible results and cumulative knowledge building.

Finally, the principle of continuous learning and adaptation recognizes that knowledge evolves. New discoveries, changing contexts, and improved methods require ongoing revision of understanding. This principle keeps the field dynamic and responsive to new challenges.""",
            "example_questions": [
                {
                    "question": f"Which principle ensures reliability in {topic}?",
                    "type": "mcq_single",
                    "options": {"A": "Personal opinion", "B": "Evidence-based reasoning", "C": "Popular consensus", "D": "Traditional beliefs"},
                    "correct_answer": {"answer": "B"},
                    "explanation": "Evidence-based reasoning provides the foundation for reliable knowledge by requiring support for all claims and conclusions."
                },
                {
                    "question": f"Why is systematic investigation important in {topic}?",
                    "type": "mcq_single",
                    "options": {"A": "It's faster than other methods", "B": "It enables reproducible results", "C": "It requires less effort", "D": "It's more entertaining"},
                    "correct_answer": {"answer": "B"},
                    "explanation": "Systematic investigation allows for reproducible results, which is essential for building reliable knowledge and enabling verification by others."
                }
            ]
        },
        {
            "title": f"Practical Applications of {topic}",
            "knowledge_content": f"""The practical applications of {topic} extend far beyond academic study, influencing numerous aspects of professional practice, daily life, and societal development. Understanding these applications helps students appreciate the real-world relevance of theoretical knowledge and motivates deeper engagement with the subject matter.

In professional contexts, {topic} provides essential tools and frameworks for problem-solving, decision-making, and strategic planning. Professionals use these concepts to analyze complex situations, develop innovative solutions, and implement effective strategies. The transferable skills gained through studying {topic} enhance career prospects across diverse fields.

Educational applications demonstrate how {topic} contributes to learning and teaching effectiveness. Educators incorporate these principles to design curricula, assess student progress, and facilitate meaningful learning experiences. Students develop metacognitive abilities that improve their capacity for independent learning and knowledge acquisition.

Social and cultural applications show how {topic} influences community development, policy formation, and social change initiatives. Understanding these connections helps students recognize their potential roles as informed citizens and change agents in society.

Technological applications reveal how {topic} drives innovation and technological advancement. From research and development to implementation and evaluation, these concepts guide the creation of new technologies and the improvement of existing systems. This connection between theory and innovation highlights the dynamic nature of knowledge application.""",
            "example_questions": [
                {
                    "question": f"How does {topic} enhance professional capabilities?",
                    "type": "mcq_single",
                    "options": {"A": "By providing ready-made solutions", "B": "Through problem-solving frameworks", "C": "By eliminating challenges", "D": "Through simplified procedures"},
                    "correct_answer": {"answer": "B"},
                    "explanation": "Professional capabilities are enhanced through frameworks that help analyze problems and develop appropriate solutions rather than providing predetermined answers."
                },
                {
                    "question": f"What role does {topic} play in technological innovation?",
                    "type": "mcq_single",
                    "options": {"A": "It slows down progress", "B": "It guides development processes", "C": "It has no influence", "D": "It only affects old technologies"},
                    "correct_answer": {"answer": "B"},
                    "explanation": "Knowledge and principles from academic fields guide technological development by providing theoretical foundations and methodological approaches."
                }
            ]
        }
    ]


def get_flashcards(app):
    @app.get("/assessment/{assessment_id}/flashcards")
    async def get_assessment_flashcards(
        assessment_id: int,
        db: Session = Depends(get_db)
    ):
        """Get all flashcards for an assessment"""
        try:
            # Verify assessment exists
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            # Get flashcards
            flashcards = db.query(Flashcard).filter(Flashcard.assessment_id == assessment_id).all()
            
            return {
                "assessment_id": assessment_id,
                "topic": assessment.topic,
                "flashcards": [
                    {
                        "id": fc.id,
                        "title": fc.title,
                        "knowledge_content": fc.knowledge_content,
                        "example_questions": fc.example_questions,
                        "created_at": fc.created_at.isoformat()
                    } for fc in flashcards
                ]
            }
            
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})


def update_flashcard_progress(app):
    @app.post("/flashcard/{flashcard_id}/progress")
    async def update_student_flashcard_progress(
        flashcard_id: int,
        progress_data: Dict,
        db: Session = Depends(get_db)
    ):
        """Update student's progress on a flashcard"""
        try:
            student_id = progress_data.get("student_id", 1)
            
            # Check if progress record exists
            existing_progress = db.query(FlashcardProgress).filter(
                FlashcardProgress.student_id == student_id,
                FlashcardProgress.flashcard_id == flashcard_id
            ).first()
            
            if existing_progress:
                # Update existing progress
                existing_progress.knowledge_viewed = progress_data.get("knowledge_viewed", existing_progress.knowledge_viewed)
                existing_progress.examples_completed = progress_data.get("examples_completed", existing_progress.examples_completed)
                existing_progress.total_time_seconds += progress_data.get("time_spent", 0)
                existing_progress.last_accessed = datetime.utcnow()
            else:
                # Create new progress record
                new_progress = FlashcardProgress(
                    student_id=student_id,
                    flashcard_id=flashcard_id,
                    knowledge_viewed=progress_data.get("knowledge_viewed", False),
                    examples_completed=progress_data.get("examples_completed", 0),
                    total_time_seconds=progress_data.get("time_spent", 0)
                )
                db.add(new_progress)
            
            db.commit()
            
            return {"message": "Progress updated successfully"}
            
        except Exception as e:
            db.rollback()
            return JSONResponse(status_code=500, content={"error": str(e)})


def track_question_time(app):
    @app.post("/attempt/{attempt_id}/question-time")
    async def record_question_time(
        attempt_id: int,
        time_data: Dict,
        db: Session = Depends(get_db)
    ):
        """Record time spent on a specific question"""
        try:
            # Verify attempt exists
            attempt = db.query(TestAttempt).filter(TestAttempt.id == attempt_id).first()
            if not attempt:
                raise HTTPException(status_code=404, detail="Test attempt not found")
            
            # Record question time
            question_time = QuestionTime(
                test_attempt_id=attempt_id,
                question_id=time_data["question_id"],
                time_spent_seconds=time_data["time_spent_seconds"],
                started_at=datetime.fromisoformat(time_data["started_at"].replace("Z", "+00:00")),
                completed_at=datetime.fromisoformat(time_data["completed_at"].replace("Z", "+00:00"))
            )
            
            db.add(question_time)
            
            # Update attempt's per_question_times
            if not attempt.per_question_times:
                attempt.per_question_times = {}
            
            attempt.per_question_times[str(time_data["question_id"])] = time_data["time_spent_seconds"]
            
            db.commit()
            
            return {"message": "Question time recorded successfully"}
            
        except Exception as e:
            db.rollback()
            return JSONResponse(status_code=500, content={"error": str(e)})

def generate_analytics_visualization(app):
    @app.get("/assessment/{assessment_id}/analytics-visualization")
    async def create_analytics_visualization(assessment_id: int, db: Session = Depends(get_db)):
        """Generate analytics visualization and insights using Gemini API"""
        try:
            # Get assessment and statistics
            assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
            if not assessment:
                raise HTTPException(status_code=404, detail="Assessment not found")
            
            class_stats = db.query(ClassStatistics).filter(
                ClassStatistics.assessment_id == assessment_id
            ).first()
            
            if not class_stats:
                await update_class_statistics(assessment_id, db)
                class_stats = db.query(ClassStatistics).filter(
                    ClassStatistics.assessment_id == assessment_id
                ).first()
            
            if not class_stats:
                return {"message": "No data available for visualization"}
            
            # Get all test attempts for this assessment
            attempts = db.query(TestAttempt).filter(
                TestAttempt.assessment_id == assessment_id,
                TestAttempt.status == AttemptStatus.completed
            ).all()
            
            if GEMINI_API_KEY and attempts:
                try:
                    model = genai.GenerativeModel('gemini-1.5-flash')
                    
                    # Prepare data for analysis
                    analytics_data = {
                        "assessment_topic": assessment.topic,
                        "total_students": class_stats.total_students,
                        "completed_students": class_stats.completed_students,
                        "average_score": class_stats.average_score,
                        "pass_rate": class_stats.pass_rate,
                        "average_time": class_stats.average_time_seconds,
                        "difficulty_breakdown": class_stats.difficulty_stats,
                        "bloom_level_breakdown": class_stats.bloom_level_stats,
                        "question_performance": class_stats.question_stats,
                        "individual_scores": [attempt.total_score for attempt in attempts if attempt.total_score],
                        "completion_times": [attempt.time_spent_seconds for attempt in attempts if attempt.time_spent_seconds]
                    }
                    
                    prompt = f"""Analyze the following assessment analytics data and provide insights and recommendations:

Assessment Topic: {analytics_data['assessment_topic']}
Total Students: {analytics_data['total_students']}
Completed Students: {analytics_data['completed_students']}
Average Score: {analytics_data['average_score']:.1f}%
Pass Rate: {analytics_data['pass_rate']:.1f}%
Average Completion Time: {analytics_data['average_time']:.0f} seconds

Individual Scores: {analytics_data['individual_scores']}
Completion Times: {analytics_data['completion_times']}
Difficulty Performance: {analytics_data['difficulty_breakdown']}
Bloom Level Performance: {analytics_data['bloom_level_breakdown']}

Please provide:
1. A detailed analysis of student performance patterns
2. Identification of strengths and weaknesses
3. Specific recommendations for improving teaching and learning
4. ASCII art visualization of score distribution (histogram-style)
5. Key insights about time management patterns
6. Suggestions for assessment improvements

Format the response as JSON:
{{
    "performance_analysis": "Detailed analysis...",
    "strengths": ["strength 1", "strength 2"],
    "weaknesses": ["weakness 1", "weakness 2"],
    "recommendations": ["recommendation 1", "recommendation 2"],
    "ascii_visualization": "ASCII histogram of scores...",
    "time_insights": "Analysis of completion times...",
    "assessment_improvements": ["improvement 1", "improvement 2"]
}}"""

                    response = model.generate_content(prompt)
                    
                    # Parse JSON response
                    import re
                    json_match = re.search(r'\{.*\}', response.text, re.DOTALL)
                    if json_match:
                        insights = json.loads(json_match.group())
                        return {
                            "assessment_id": assessment_id,
                            "raw_analytics": analytics_data,
                            "ai_insights": insights,
                            "generated_at": datetime.utcnow().isoformat()
                        }
                    else:
                        return create_fallback_analytics(analytics_data)
                        
                except Exception as e:
                    print(f"Error generating analytics with Gemini: {e}")
                    return create_fallback_analytics(analytics_data)
            else:
                # Create basic analytics without AI
                analytics_data = {
                    "assessment_topic": assessment.topic,
                    "total_students": class_stats.total_students if class_stats else 0,
                    "completed_students": class_stats.completed_students if class_stats else 0,
                    "average_score": class_stats.average_score if class_stats else 0,
                    "pass_rate": class_stats.pass_rate if class_stats else 0
                }
                return create_fallback_analytics(analytics_data)
                
        except Exception as e:
            return JSONResponse(status_code=500, content={"error": str(e)})

def create_fallback_analytics(data):
    """Create basic analytics when Gemini is unavailable"""
    score_ranges = {"0-20": 0, "21-40": 0, "41-60": 0, "61-80": 0, "81-100": 0}
    
    if "individual_scores" in data:
        for score in data["individual_scores"]:
            if score <= 20:
                score_ranges["0-20"] += 1
            elif score <= 40:
                score_ranges["21-40"] += 1
            elif score <= 60:
                score_ranges["41-60"] += 1
            elif score <= 80:
                score_ranges["61-80"] += 1
            else:
                score_ranges["81-100"] += 1
    
    # Create simple ASCII histogram
    max_count = max(score_ranges.values()) if any(score_ranges.values()) else 1
    ascii_chart = "Score Distribution:\n"
    for range_name, count in score_ranges.items():
        bar_length = int((count / max_count) * 20) if max_count > 0 else 0
        bar = "█" * bar_length
        ascii_chart += f"{range_name}%: {bar} ({count})\n"
    
    return {
        "assessment_id": data.get("assessment_id", 0),
        "raw_analytics": data,
        "ai_insights": {
            "performance_analysis": f"Assessment on {data['assessment_topic']} completed by {data['completed_students']} students with {data['average_score']:.1f}% average score.",
            "strengths": ["Students completed the assessment", "Data collected successfully"],
            "weaknesses": ["More detailed analysis needed"],
            "recommendations": ["Review individual question performance", "Consider additional practice materials"],
            "ascii_visualization": ascii_chart,
            "time_insights": "Completion time analysis requires more data points.",
            "assessment_improvements": ["Add more varied question types", "Include immediate feedback"]
        },
        "generated_at": datetime.utcnow().isoformat()
    }

