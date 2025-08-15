#!/usr/bin/env python3
"""
Final demonstration of the PDF Ingestion System
"""
import requests
import json
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

BASE_URL = "http://localhost:8001"

def create_demo_pdf():
    """Create a demo NCERT-style PDF"""
    filename = "demo_ncert.pdf"
    
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter
    
    # Title page
    c.drawString(100, height - 100, "NCERT Science Textbook")
    c.drawString(100, height - 120, "Class 9")
    c.drawString(100, height - 160, "Chapter 3: Atoms and Molecules")
    c.drawString(100, height - 200, "")
    c.drawString(100, height - 230, "3.1 Laws of Chemical Combination")
    c.drawString(100, height - 260, "")
    c.drawString(100, height - 290, "In the eighteenth century, chemists studied the")
    c.drawString(100, height - 310, "quantitative aspects of chemical reactions.")
    c.drawString(100, height - 330, "The experiments of Lavoisier and others led to")
    c.drawString(100, height - 350, "important laws of chemical combination.")
    c.drawString(100, height - 380, "")
    c.drawString(100, height - 400, "3.1.1 Law of Conservation of Mass")
    c.drawString(100, height - 430, "This law states that mass can neither be created")
    c.drawString(100, height - 450, "nor destroyed in a chemical reaction.")
    c.drawString(100, height - 480, "")
    c.drawString(100, height - 500, "Example: When 2g of hydrogen reacts with 16g of")
    c.drawString(100, height - 520, "oxygen, 18g of water is formed.")
    c.drawString(100, height - 540, "Total mass before reaction = 2 + 16 = 18g")
    c.drawString(100, height - 560, "Total mass after reaction = 18g")
    
    c.save()
    print(f"✅ Demo PDF created: {filename}")
    return filename

def demonstrate_system():
    """Demonstrate the complete PDF ingestion system"""
    print("🚀 PDF Ingestion System Demonstration")
    print("=" * 60)
    
    # Step 1: Show available engines
    print("\n📋 Step 1: Check available PDF processing engines")
    response = requests.get(f"{BASE_URL}/admin/pdf-ingestion/engines?teacher_id=1")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Available engines: {', '.join(data['available_engines'])}")
        print(f"   Recommended: {data['recommended_engine']}")
    
    # Step 2: Show system status
    print("\n📊 Step 2: Check system processing status")
    response = requests.get(f"{BASE_URL}/admin/pdf-ingestion/processing-status?teacher_id=1")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ System status: {data['system_status']}")
        print(f"   Background processing: {'Enabled' if data['celery_available'] else 'Disabled (using sync fallback)'}")
        if 'database_stats' in data:
            stats = data['database_stats']
            print(f"   Lessons in database: {stats['total_lessons']}")
            print(f"   Success rate: {stats['success_rate']:.1f}%")
    
    # Step 3: Create and test PDF extraction
    print("\n📄 Step 3: Test PDF text extraction")
    pdf_file = create_demo_pdf()
    
    try:
        with open(pdf_file, 'rb') as f:
            files = {'file': (pdf_file, f, 'application/pdf')}
            data = {'teacher_id': 1, 'preferred_engine': 'pdfplumber'}
            
            response = requests.post(f"{BASE_URL}/admin/pdf-ingestion/test-extraction", files=files, data=data)
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Text extraction successful!")
                print(f"   Engine used: {result['engine_used']}")
                print(f"   Words extracted: {result['word_count']}")
                print(f"   Characters: {result['character_count']}")
                print(f"   Preview: {result['text_preview'][:100]}...")
            else:
                print(f"❌ Extraction failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Error during extraction: {e}")
    
    # Step 4: Upload and process PDF
    print("\n💾 Step 4: Upload and process PDF lesson content")
    
    try:
        with open(pdf_file, 'rb') as f:
            files = {'file': (pdf_file, f, 'application/pdf')}
            data = {
                'grade': 9,
                'subject': 'Science',
                'lesson_title': 'Atoms and Molecules - Laws of Chemical Combination',
                'chapter_number': 3,
                'teacher_id': 1,
                'preferred_engine': 'pdfplumber'
            }
            
            response = requests.post(f"{BASE_URL}/admin/pdf-ingestion/upload-sync", files=files, data=data)
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ PDF processed and stored successfully!")
                print(f"   Lesson ID: {result['id']}")
                print(f"   Grade: {result['grade']}")
                print(f"   Subject: {result['subject']}")
                print(f"   Title: {result['lesson_title']}")
                print(f"   Word count: {result['word_count']}")
                print(f"   Status: {result['extraction_status']}")
                lesson_id = result['id']
            else:
                print(f"❌ Upload failed: {response.status_code}")
                lesson_id = None
    except Exception as e:
        print(f"❌ Error during upload: {e}")
        lesson_id = None
    
    # Step 5: Retrieve lesson content
    print("\n📚 Step 5: Retrieve stored lesson content")
    response = requests.get(f"{BASE_URL}/lesson-content?teacher_id=1&limit=5")
    
    if response.status_code == 200:
        lessons = response.json()
        print(f"✅ Found {len(lessons)} lesson(s) in database:")
        
        for i, lesson in enumerate(lessons, 1):
            print(f"   {i}. {lesson['lesson_title']}")
            print(f"      Grade {lesson['grade']} • {lesson['subject']}")
            print(f"      {lesson['word_count']} words • Status: {lesson['extraction_status']}")
            print(f"      Created: {lesson['created_at'][:10]}")
    
    # Clean up
    import os
    if os.path.exists(pdf_file):
        os.remove(pdf_file)
    
    print("\n" + "=" * 60)
    print("🎉 PDF Ingestion System Demonstration Complete!")
    print("\n✅ Features demonstrated:")
    print("   • Multiple PDF processing engines (PyMuPDF, pdfplumber, PyPDF2)")
    print("   • Text extraction with cleaning and markdown conversion")
    print("   • Synchronous and asynchronous processing")
    print("   • Database storage with metadata")
    print("   • RESTful API endpoints for management")
    print("   • Error handling and validation")
    print("   • Content retrieval and filtering")
    
    print("\n🔧 System capabilities:")
    print("   • Extracts up to 1500 words from PDFs (configurable)")
    print("   • Prefers first 3 pages for content extraction")
    print("   • Supports grade/subject/chapter organization")
    print("   • Background processing with Celery (when available)")
    print("   • Fallback to synchronous processing")
    print("   • Teacher authentication and authorization")

if __name__ == "__main__":
    demonstrate_system()
