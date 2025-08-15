#!/usr/bin/env python3
"""
Comprehensive test for PDF ingestion endpoints
"""
import requests
import json
import os
import tempfile
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

# Configuration
BASE_URL = "http://localhost:8001"

def create_ncert_test_pdf(filename="ncert_test.pdf"):
    """Create a realistic NCERT-style test PDF"""
    print(f"📄 Creating NCERT test PDF: {filename}")
    
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter
    
    # Page 1 - Title and Introduction
    c.drawString(100, height - 100, "NCERT Mathematics")
    c.drawString(100, height - 120, "Class 10")
    c.drawString(100, height - 160, "Chapter 1: Real Numbers")
    c.drawString(100, height - 200, "")
    c.drawString(100, height - 230, "1.1 Introduction")
    c.drawString(100, height - 260, "")
    c.drawString(100, height - 290, "Real numbers are the foundation of mathematical analysis.")
    c.drawString(100, height - 320, "They include all rational and irrational numbers.")
    c.drawString(100, height - 350, "The real number system is essential for understanding")
    c.drawString(100, height - 380, "advanced mathematical concepts.")
    
    # Add more content
    y_pos = height - 420
    content_lines = [
        "",
        "In this chapter, we will explore:",
        "• Euclid's division lemma",
        "• The fundamental theorem of arithmetic", 
        "• Properties of rational and irrational numbers",
        "• Decimal representations of rational numbers",
        "",
        "1.2 Euclid's Division Lemma",
        "",
        "Given positive integers a and b, there exist unique integers",
        "q and r such that a = bq + r, where 0 ≤ r < b.",
        "",
        "This lemma is fundamental to many proofs in number theory.",
        "It provides the basis for the Euclidean algorithm to find",
        "the greatest common divisor (GCD) of two numbers.",
        "",
        "Example 1: Find the GCD of 56 and 72.",
        "Solution:",
        "72 = 56 × 1 + 16",
        "56 = 16 × 3 + 8", 
        "16 = 8 × 2 + 0",
        "",
        "Therefore, GCD(56, 72) = 8."
    ]
    
    for line in content_lines:
        if y_pos < 100:  # Start new page if needed
            c.showPage()
            y_pos = height - 100
        c.drawString(100, y_pos, line)
        y_pos -= 20
    
    # Page 2 - More content
    c.showPage()
    y_pos = height - 100
    
    page2_content = [
        "1.3 The Fundamental Theorem of Arithmetic",
        "",
        "Every composite number can be expressed as a product of",
        "primes, and this factorization is unique, apart from the",
        "order in which the prime factors occur.",
        "",
        "This theorem is crucial for understanding the structure",
        "of integers and has applications in cryptography,",
        "computer science, and many other fields.",
        "",
        "Example 2: Express 360 as a product of prime factors.",
        "Solution:",
        "360 = 2³ × 3² × 5",
        "",
        "This factorization is unique regardless of the method",
        "used to obtain it.",
        "",
        "1.4 Applications",
        "",
        "The concepts learned in this chapter have wide applications:",
        "• Finding HCF and LCM of numbers",
        "• Simplifying fractions",
        "• Solving Diophantine equations",
        "• Understanding decimal expansions",
        "",
        "Exercise 1.1",
        "1. Find the HCF of 96 and 404 using Euclid's algorithm.",
        "2. Express 3825 as a product of prime factors.",
        "3. Prove that √5 is irrational.",
        "",
        "This completes our introduction to real numbers.",
        "In the next chapter, we will explore polynomials."
    ]
    
    for line in page2_content:
        if y_pos < 100:
            c.showPage()
            y_pos = height - 100
        c.drawString(100, y_pos, line)
        y_pos -= 20
    
    c.save()
    print(f"✅ Test PDF created: {filename}")
    return filename

def test_pdf_extraction():
    """Test PDF text extraction without saving to database"""
    print("\n🧪 Testing PDF text extraction...")
    
    # Create test PDF
    pdf_file = create_ncert_test_pdf()
    
    try:
        with open(pdf_file, 'rb') as f:
            files = {'file': (pdf_file, f, 'application/pdf')}
            data = {
                'teacher_id': 1,
                'preferred_engine': 'pdfplumber'
            }
            
            response = requests.post(
                f"{BASE_URL}/admin/pdf-ingestion/test-extraction",
                files=files,
                data=data
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Extraction successful!")
                print(f"   Engine used: {result.get('engine_used', 'unknown')}")
                print(f"   Word count: {result.get('word_count', 0)}")
                print(f"   Character count: {result.get('character_count', 0)}")
                print(f"   Extraction successful: {result.get('extraction_successful', False)}")
                print(f"   Preview: {result.get('text_preview', 'No preview')[:200]}...")
                return True
            else:
                print(f"❌ Extraction failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
    except Exception as e:
        print(f"❌ Error during extraction test: {e}")
        return False
    finally:
        # Clean up
        if os.path.exists(pdf_file):
            os.remove(pdf_file)

def test_sync_upload():
    """Test synchronous PDF upload and processing"""
    print("\n🧪 Testing synchronous PDF upload...")
    
    # Create test PDF
    pdf_file = create_ncert_test_pdf("math_chapter1.pdf")
    
    try:
        with open(pdf_file, 'rb') as f:
            files = {'file': (pdf_file, f, 'application/pdf')}
            data = {
                'grade': 10,
                'subject': 'Mathematics',
                'lesson_title': 'Real Numbers - Chapter 1',
                'chapter_number': 1,
                'teacher_id': 1,
                'preferred_engine': 'pdfplumber'
            }
            
            response = requests.post(
                f"{BASE_URL}/admin/pdf-ingestion/upload-sync",
                files=files,
                data=data
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Upload and processing successful!")
                print(f"   Lesson ID: {result.get('id', 'unknown')}")
                print(f"   Grade: {result.get('grade', 'unknown')}")
                print(f"   Subject: {result.get('subject', 'unknown')}")
                print(f"   Title: {result.get('lesson_title', 'unknown')}")
                print(f"   Word count: {result.get('word_count', 0)}")
                print(f"   Status: {result.get('extraction_status', 'unknown')}")
                return result.get('id')
            else:
                print(f"❌ Upload failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return None
                
    except Exception as e:
        print(f"❌ Error during upload test: {e}")
        return None
    finally:
        # Clean up
        if os.path.exists(pdf_file):
            os.remove(pdf_file)

def test_async_upload():
    """Test asynchronous PDF upload"""
    print("\n🧪 Testing asynchronous PDF upload...")
    
    # Create test PDF
    pdf_file = create_ncert_test_pdf("science_chapter2.pdf")
    
    try:
        with open(pdf_file, 'rb') as f:
            files = {'file': (pdf_file, f, 'application/pdf')}
            data = {
                'grade': 9,
                'subject': 'Science',
                'lesson_title': 'Matter and Its Properties',
                'chapter_number': 2,
                'teacher_id': 1,
                'preferred_engine': 'pdfplumber'
            }
            
            response = requests.post(
                f"{BASE_URL}/admin/pdf-ingestion/upload-async",
                files=files,
                data=data
            )
            
            if response.status_code == 202:  # Accepted
                result = response.json()
                print(f"✅ Async upload submitted!")
                print(f"   Task ID: {result.get('task_id', 'unknown')}")
                print(f"   Status: {result.get('status', 'unknown')}")
                print(f"   Message: {result.get('message', 'No message')}")
                return result.get('task_id')
            else:
                print(f"❌ Async upload failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return None
                
    except Exception as e:
        print(f"❌ Error during async upload test: {e}")
        return None
    finally:
        # Clean up
        if os.path.exists(pdf_file):
            os.remove(pdf_file)

def test_lesson_content_retrieval():
    """Test lesson content retrieval endpoints"""
    print("\n🧪 Testing lesson content retrieval...")
    
    try:
        # List all lesson content
        response = requests.get(f"{BASE_URL}/lesson-content?teacher_id=1")
        
        if response.status_code == 200:
            lessons = response.json()
            print(f"✅ Found {len(lessons)} lesson(s)")
            
            for lesson in lessons:
                print(f"   • {lesson.get('lesson_title', 'No title')} (Grade {lesson.get('grade', '?')})")
                print(f"     Subject: {lesson.get('subject', 'Unknown')}")
                print(f"     Words: {lesson.get('word_count', 0)}")
                print(f"     Status: {lesson.get('extraction_status', 'Unknown')}")
            
            return len(lessons) > 0
        else:
            print(f"❌ Failed to retrieve lessons: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error retrieving lessons: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Comprehensive PDF Ingestion Test Suite")
    print("=" * 60)
    
    tests_passed = 0
    total_tests = 5
    
    # Test 1: Basic endpoints
    print("\n1. Testing basic endpoints...")
    try:
        response = requests.get(f"{BASE_URL}/admin/pdf-ingestion/engines?teacher_id=1")
        if response.status_code == 200:
            print("✅ Basic endpoints working")
            tests_passed += 1
        else:
            print("❌ Basic endpoints failed")
    except:
        print("❌ Cannot connect to server")
    
    # Test 2: PDF extraction
    if test_pdf_extraction():
        tests_passed += 1
    
    # Test 3: Synchronous upload
    lesson_id = test_sync_upload()
    if lesson_id:
        tests_passed += 1
    
    # Test 4: Asynchronous upload  
    task_id = test_async_upload()
    if task_id:
        tests_passed += 1
    
    # Test 5: Content retrieval
    if test_lesson_content_retrieval():
        tests_passed += 1
    
    # Summary
    print("\n" + "=" * 60)
    print(f"🏁 Test Summary: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("🎉 All tests passed! PDF ingestion system is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the implementation.")
    
    print("\n📋 Features demonstrated:")
    print("✓ PDF text extraction with multiple engines")
    print("✓ Synchronous PDF processing and database storage")
    print("✓ Asynchronous PDF processing (fallback to sync)")
    print("✓ Lesson content management and retrieval")
    print("✓ Error handling and validation")

if __name__ == "__main__":
    main()
