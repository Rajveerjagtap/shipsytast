#!/usr/bin/env python3
"""
Test script to verify PDF upload functionality works end-to-end
"""

import os
import requests
import tempfile
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

def create_test_pdf():
    """Create a simple test PDF with lesson content"""
    
    # Create a temporary PDF file
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
        pdf_path = tmp_file.name
    
    # Create PDF content
    c = canvas.Canvas(pdf_path, pagesize=letter)
    width, height = letter
    
    # Add title
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, height - 100, "Test Lesson: Introduction to Algebra")
    
    # Add content
    c.setFont("Helvetica", 12)
    content = [
        "",
        "Chapter 1: Basic Algebraic Concepts",
        "",
        "What is Algebra?",
        "Algebra is a branch of mathematics that uses symbols and letters",
        "to represent numbers and quantities in formulas and equations.",
        "",
        "Key Concepts:",
        "• Variables: Letters that represent unknown values (x, y, z)",
        "• Constants: Fixed numerical values",
        "• Expressions: Combinations of variables and constants",
        "• Equations: Mathematical statements that show equality",
        "",
        "Examples:",
        "1. Simple equation: x + 5 = 10",
        "2. Linear expression: 3x + 2y",
        "3. Quadratic equation: x² + 2x + 1 = 0",
        "",
        "Applications:",
        "Algebra is used in:",
        "- Engineering and physics calculations",
        "- Economic modeling and finance",
        "- Computer science and programming",
        "- Everyday problem solving",
        "",
        "Practice Problems:",
        "1. Solve for x: 2x + 7 = 15",
        "2. Simplify: (x + 3)(x - 2)",
        "3. Find the value of y when x = 4 in: y = 2x + 1",
        "",
        "Understanding algebra provides the foundation for advanced",
        "mathematical concepts and real-world problem solving skills."
    ]
    
    y_position = height - 140
    for line in content:
        if line.strip():
            c.drawString(100, y_position, line)
        y_position -= 20
        
        # Start new page if needed
        if y_position < 100:
            c.showPage()
            y_position = height - 100
    
    c.save()
    return pdf_path

def test_pdf_upload():
    """Test the PDF upload endpoint"""
    
    print("🔬 Testing PDF Upload Functionality...")
    
    # Create test PDF
    print("📄 Creating test PDF...")
    pdf_path = create_test_pdf()
    
    try:
        # Prepare upload data
        upload_data = {
            'grade': '9',
            'subject': 'Mathematics',
            'lesson_title': 'Introduction to Algebra',
            'chapter_number': '1',
            'teacher_id': '1'
        }
        
        # Upload the PDF
        print("📤 Uploading PDF to backend...")
        with open(pdf_path, 'rb') as pdf_file:
            files = {'file': ('test_algebra.pdf', pdf_file, 'application/pdf')}
            
            response = requests.post(
                'http://localhost:8000/lesson-content/upload',
                data=upload_data,
                files=files
            )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ PDF upload successful!")
            print(f"   📋 Lesson ID: {result.get('id', 'unknown')}")
            print(f"   📚 Title: {result.get('lesson_title', 'unknown')}")
            print(f"   📊 Word count: {result.get('word_count', 'unknown')}")
            print(f"   🎯 Grade: {result.get('grade', 'unknown')}")
            print(f"   📖 Subject: {result.get('subject', 'unknown')}")
            
            # Test if lesson appears in list
            print("\n🔍 Verifying lesson appears in content list...")
            list_response = requests.get(
                f"http://localhost:8000/lesson-content?teacher_id=1&grade=9&subject=Mathematics"
            )
            
            if list_response.status_code == 200:
                lessons = list_response.json()
                uploaded_lesson = next(
                    (lesson for lesson in lessons if lesson.get('id') == result.get('id')), 
                    None
                )
                
                if uploaded_lesson:
                    print("✅ Lesson successfully appears in content list!")
                    print(f"   📝 Content preview: {uploaded_lesson.get('cleaned_markdown', '')[:100]}...")
                else:
                    print("❌ Lesson not found in content list")
            else:
                print("❌ Failed to retrieve content list")
                
        else:
            print(f"❌ PDF upload failed: {response.status_code}")
            print(f"   Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Error during upload test: {str(e)}")
        
    finally:
        # Clean up test PDF
        if os.path.exists(pdf_path):
            os.unlink(pdf_path)
            print("🧹 Cleaned up test PDF file")

def test_frontend_integration():
    """Test that frontend can access the uploaded content"""
    
    print("\n🌐 Testing Frontend Integration...")
    
    try:
        # Test the API endpoints that frontend uses
        response = requests.get("http://localhost:8000/lesson-content?teacher_id=1&limit=10")
        
        if response.status_code == 200:
            lessons = response.json()
            print(f"✅ Frontend can access {len(lessons)} lessons")
            
            if lessons:
                # Show a sample lesson
                sample = lessons[0]
                print(f"   📋 Sample lesson: {sample.get('lesson_title', 'Unknown')}")
                print(f"   🎯 Grade {sample.get('grade', 'Unknown')} - {sample.get('subject', 'Unknown')}")
                
                # Test filtering
                grade_10_response = requests.get("http://localhost:8000/lesson-content?teacher_id=1&grade=10")
                if grade_10_response.status_code == 200:
                    grade_10_lessons = grade_10_response.json()
                    print(f"   🔍 Found {len(grade_10_lessons)} Grade 10 lessons")
                
            else:
                print("   ℹ️  No lessons found (upload some content first)")
                
        else:
            print(f"❌ Frontend API test failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Frontend integration test error: {str(e)}")

if __name__ == "__main__":
    print("🚀 PDF Upload End-to-End Test")
    print("=" * 50)
    
    # Test PDF upload
    test_pdf_upload()
    
    # Test frontend integration
    test_frontend_integration()
    
    print("\n✨ Test completed!")
    print("🌐 You can now test the frontend at: http://localhost:5174")
    print("📋 Path: Select Teacher → Lesson Content Management → Upload New Content")
