#!/usr/bin/env python3
"""
Database migration script to create all tables with new schema
"""
import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from database import Base, engine
    print("Database imports successful")
    print(f"Engine URL: {engine.url}")
    
    # Import all models to register them with Base
    from models import (
        User, Assessment, AssignmentSetting, TestAttempt, Question,
        StudentResponse, PerformanceProfile, ClassStatistics,
        QuestionTime, Flashcard, FlashcardProgress, LessonContent, EducationalContent
    )
    print("Model imports successful")
    
    def migrate_database():
        """Drop all tables and recreate with new schema"""
        print("Creating database with new schema...")
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        # Check if database file was created
        if os.path.exists('assessment.db'):
            print("Database file created successfully!")
        else:
            print("Warning: Database file not found!")
        
        print("Database migration completed successfully!")

    if __name__ == "__main__":
        migrate_database()
        
except Exception as e:
    print(f"Error during migration: {e}")
    import traceback
    traceback.print_exc()
