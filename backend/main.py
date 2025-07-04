from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(title="EduJagat API", description="Educational Platform API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple user type selection endpoint
class UserTypeSelection(BaseModel):
    user_type: str  # "student" or "teacher"

@app.post("/select-user-type")
async def select_user_type(selection: UserTypeSelection):
    if selection.user_type not in ["student", "teacher"]:
        raise HTTPException(status_code=400, detail="Invalid user type. Must be 'student' or 'teacher'")
    
    return JSONResponse(
        status_code=200, 
        content={
            "message": f"User type selected: {selection.user_type}",
            "user_type": selection.user_type
        }
    )

@app.get("/health")
async def health_check():
    """Health check endpoint for Docker"""
    return {"status": "healthy", "message": "EduJagat API is running"}

@app.get("/")
async def root():
    return {"message": "EduJagat API - Select Student or Teacher"}

# Import simplified assessment routes
from routes.assesment import (
    create_assessment_simple, list_assessments_simple, submit_student_response, 
    complete_assessment, get_student_statistics,
    get_statistics_endpoints, student_performance_endpoints,
    create_flashcards, get_flashcards, update_flashcard_progress, track_question_time,
    generate_analytics_visualization
)

# Import lesson content routes
from routes.lesson_content import (
    create_lesson_content_routes, get_lesson_by_content_similarity,
    create_educational_content_endpoints, get_text_excerpt_endpoints
)

# Import admin ingestion routes
from routes.admin_ingestion import create_admin_ingestion_routes

create_assessment_simple(app)
list_assessments_simple(app)
submit_student_response(app)
complete_assessment(app)
get_student_statistics(app)
get_statistics_endpoints(app)
student_performance_endpoints(app)
create_flashcards(app)
get_flashcards(app)
update_flashcard_progress(app)
track_question_time(app)
generate_analytics_visualization(app)

# Register lesson content routes
create_lesson_content_routes(app)
get_lesson_by_content_similarity(app)
create_educational_content_endpoints(app)
get_text_excerpt_endpoints(app)

# Register admin ingestion routes
create_admin_ingestion_routes(app)

@app.post("/logout")
async def logout():
    """Handle user logout"""
    try:
        # Here you could add session cleanup logic if using sessions
        # For now, we'll just return a success response
        return JSONResponse(
            status_code=200,
            content={
                "message": "Successfully logged out",
                "success": True
            }
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "message": "Error during logout",
                "error": str(e)
            }
        )

@app.get("/auth/status")
async def auth_status():
    """Check authentication status"""
    return JSONResponse(
        status_code=200,
        content={
            "authenticated": False,  # This would be True if using actual sessions
            "message": "Authentication status checked"
        }
    )

@app.post("/auth/clear-session")
async def clear_session():
    """Clear all session data"""
    try:
        # Clear any backend session data here
        return JSONResponse(
            status_code=200,
            content={
                "message": "Session cleared successfully",
                "success": True
            }
        )
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "message": "Error clearing session",
                "error": str(e)
            }
        )