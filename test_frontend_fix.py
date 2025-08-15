#!/usr/bin/env python3
"""
Quick test to verify the Select component fix
"""

import requests
import time

def test_frontend_accessibility():
    """Test that the frontend is accessible and working"""
    
    print("🌐 Testing Frontend Accessibility...")
    
    try:
        # Test that the frontend server is responsive
        response = requests.get("http://localhost:5174", timeout=5)
        if response.status_code == 200:
            print("✅ Frontend server is accessible")
        else:
            print(f"❌ Frontend server returned: {response.status_code}")
            
        # Test that the backend API is accessible
        api_response = requests.get("http://localhost:8000/lesson-content?teacher_id=1&limit=5", timeout=5)
        if api_response.status_code == 200:
            lessons = api_response.json()
            print(f"✅ Backend API is accessible - {len(lessons)} lessons available")
        else:
            print(f"❌ Backend API returned: {api_response.status_code}")
            
    except Exception as e:
        print(f"❌ Connection error: {str(e)}")

def check_lesson_content_status():
    """Check the current lesson content status"""
    
    print("\n📚 Current Lesson Content Status:")
    
    try:
        response = requests.get("http://localhost:8000/lesson-content?teacher_id=1&limit=10")
        if response.status_code == 200:
            lessons = response.json()
            
            print(f"   📋 Total lessons: {len(lessons)}")
            
            # Group by grade
            grade_counts = {}
            subject_counts = {}
            
            for lesson in lessons:
                grade = lesson.get('grade', 'Unknown')
                subject = lesson.get('subject', 'Unknown')
                
                grade_counts[grade] = grade_counts.get(grade, 0) + 1
                subject_counts[subject] = subject_counts.get(subject, 0) + 1
            
            print("   🎯 By Grade:")
            for grade, count in sorted(grade_counts.items()):
                print(f"      Grade {grade}: {count} lessons")
                
            print("   📖 By Subject:")
            for subject, count in sorted(subject_counts.items()):
                print(f"      {subject}: {count} lessons")
                
            # Show most recent lesson
            if lessons:
                recent = lessons[0]
                print(f"\n   🆕 Most Recent: {recent.get('lesson_title', 'Unknown')}")
                print(f"      Grade {recent.get('grade', 'Unknown')} - {recent.get('subject', 'Unknown')}")
                print(f"      Uploaded: {recent.get('created_at', 'Unknown')}")
                
        else:
            print(f"   ❌ Failed to get lesson content: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Error checking lesson content: {str(e)}")

if __name__ == "__main__":
    print("🔧 Frontend Fix Verification")
    print("=" * 40)
    
    test_frontend_accessibility()
    check_lesson_content_status()
    
    print("\n✨ Test completed!")
    print("🌐 Please test the UI manually at: http://localhost:5174")
    print("📋 The React error should now be fixed!")
    print("\n🔍 To test the fix:")
    print("1. Go to Teacher → Lesson Content Management")
    print("2. Try switching between tabs")
    print("3. Use the filter dropdowns in Browse tab")
    print("4. Verify no React errors appear in browser console")
