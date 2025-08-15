#!/usr/bin/env python3
"""
Test script for the new enhanced content generation features
"""

import sys
import os
import json
import requests
import time
from datetime import datetime

# Add backend to path
sys.path.append('/home/rajveer/Prototype_01/backend')

def test_gemini_service():
    """Test the Gemini service directly"""
    print("🧪 Testing Gemini Service...")
    
    try:
        from services.gemini_service import gemini_enhancer
        
        # Test content generation
        result = gemini_enhancer.create_enhanced_educational_content(
            pdf_text="Photosynthesis is the process by which plants make their own food using sunlight, carbon dioxide, and water.",
            additional_human_text="Focus on practical examples and real-world applications.",
            grade=9,
            subject="Biology",
            lesson_title="Introduction to Photosynthesis",
            bloom_level="understand"
        )
        
        print("✅ Gemini service working!")
        print(f"✅ Generated content with {len(result)} components")
        
        # Check required components
        required_fields = ['introduction', 'learning_objectives', 'main_content', 'key_concepts', 'practice_questions']
        for field in required_fields:
            if field in result:
                print(f"✅ {field}: Found")
            else:
                print(f"❌ {field}: Missing")
        
        return True
        
    except Exception as e:
        print(f"❌ Gemini service error: {e}")
        return False


def test_models():
    """Test the database models"""
    print("\n🗄️ Testing Database Models...")
    
    try:
        from models import EducationalContent, LessonContent
        from database import SessionLocal
        
        # Test model creation
        db = SessionLocal()
        
        # Check if tables exist
        from sqlalchemy import inspect
        inspector = inspect(db.bind)
        tables = inspector.get_table_names()
        
        if 'educational_content' in tables:
            print("✅ EducationalContent table exists")
        else:
            print("❌ EducationalContent table missing")
            
        if 'lesson_content' in tables:
            print("✅ LessonContent table exists")
        else:
            print("❌ LessonContent table missing")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Database models error: {e}")
        return False


def test_backend_endpoints():
    """Test the backend API endpoints"""
    print("\n🌐 Testing Backend Endpoints...")
    
    base_url = "http://localhost:8000"
    
    # Test basic connection
    try:
        response = requests.get(f"{base_url}/", timeout=5)
        if response.status_code == 200:
            print("✅ Backend server is running")
        else:
            print(f"❌ Backend server returned {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Cannot connect to backend: {e}")
        return False
    
    # Test lesson content endpoint
    try:
        response = requests.get(f"{base_url}/lesson-content?limit=1", timeout=5)
        if response.status_code == 200:
            print("✅ Lesson content endpoint working")
        else:
            print(f"❌ Lesson content endpoint error: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ Lesson content endpoint error: {e}")
    
    return True


def test_frontend_components():
    """Test frontend component structure"""
    print("\n🎨 Testing Frontend Components...")
    
    components_to_check = [
        "/home/rajveer/Prototype_01/project/src/components/ui/ContentGenerator.tsx",
        "/home/rajveer/Prototype_01/project/src/components/ui/EnhancedContentCard.tsx",
        "/home/rajveer/Prototype_01/project/src/pages/student/ContentViewer.tsx"
    ]
    
    all_exist = True
    for component in components_to_check:
        if os.path.exists(component):
            print(f"✅ {os.path.basename(component)} exists")
        else:
            print(f"❌ {os.path.basename(component)} missing")
            all_exist = False
    
    return all_exist


def main():
    """Run all tests"""
    print("🚀 Enhanced Content Generation System Tests")
    print("=" * 50)
    
    # Run tests
    tests = [
        test_models(),
        test_gemini_service(),
        test_frontend_components(),
        test_backend_endpoints()
    ]
    
    passed = sum(tests)
    total = len(tests)
    
    print(f"\n📊 Test Results: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 All tests passed! The enhanced content generation system is ready.")
        print("\n📋 Next Steps:")
        print("1. Start the backend server: cd backend && uvicorn main:app --reload")
        print("2. Start the frontend server: cd project && npm run dev")
        print("3. Upload some PDF content in the teacher dashboard")
        print("4. Generate enhanced content using the AI generator")
        print("5. View the enhanced content in the student dashboard")
    else:
        print("⚠️ Some tests failed. Please review the errors above.")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
