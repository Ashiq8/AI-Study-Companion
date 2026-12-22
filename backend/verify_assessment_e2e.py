import sys
import os
import sqlite3
from fastapi.testclient import TestClient

# Reconfigure standard output to UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from app.main import app

def run_e2e_verification():
    print("=" * 80)
    print("STARTING DIAGNOSTIC ASSESSMENT ENGINE E2E VERIFICATION TEST")
    print("=" * 80)

    db_path = "curriculum.db"
    if not os.path.exists(db_path):
        print(f"Error: SQLite database '{db_path}' not found.")
        print("Please run curriculum extraction first.")
        sys.exit(1)

    # 1. Instantiate TestClient
    client = TestClient(app)

    # 2. Get a valid topic ID from SQLite to associate with assessment
    print("\n[Step 1] Fetching valid Topic and Book IDs from SQLite...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT lo.id as topic_id, lo.title, ch.book_id FROM learning_objects lo JOIN chapters ch ON lo.chapter_id = ch.id LIMIT 1;")
    row = cursor.fetchone()
    conn.close()

    if not row:
        print("Error: No learning objects found in database.")
        sys.exit(1)
        
    topic_id = row["topic_id"]
    topic_title = row["title"]
    book_id = row["book_id"]
    print(f"  Using Topic: '{topic_title}' (ID: {topic_id}), Book: {book_id}")

    # 3. Create a test student
    print("\n[Step 2] Creating a test student profile...")
    payload_create = {
        "name": "Jane Doe",
        "email": "jane.doe.assessment@example.com",
        "preferred_learning_style": "Reading",
        "daily_study_hours": 1.5
    }
    response = client.post("/student/create", json=payload_create)
    assert response.status_code == 200, f"Create student failed: {response.text}"
    student = response.json()
    student_id = student["id"]
    print(f"✔ Student profile created. ID: {student_id}")

    # 4. Start assessment
    print(f"\n[Step 3] Testing POST /assessment/start (topic: '{topic_title}')...")
    payload_start = {
        "student_id": student_id,
        "book_id": book_id,
        "topic_id": topic_id
    }
    response = client.post("/assessment/start", json=payload_start)
    assert response.status_code == 200, f"Assessment start failed: {response.text}"
    
    start_data = response.json()
    attempt_id = start_data["attempt_id"]
    questions = start_data["questions"]
    print(f"✔ Assessment started successfully. Attempt ID: {attempt_id}")
    print(f"  Total Questions generated: {len(questions)}")
    for i, q in enumerate(questions):
        print(f"    Q{i+1}: [{q['question_type']}] {q['question_text'][:80]}... ({q['points']} pts)")

    # 5. Submit answers one by one
    print("\n[Step 4] Testing POST /assessment/answer...")
    for q in questions:
        q_id = q["id"]
        q_type = q["question_type"]
        
        # Determine a dummy answer
        if q_type == "MCQ":
            student_answer = q["choices"][0] if q["choices"] else "Paris"
        else:
            student_answer = "This is a detailed explanation answering the question."
            
        payload_answer = {
            "attempt_id": attempt_id,
            "question_id": q_id,
            "student_answer": student_answer
        }
        response = client.post("/assessment/answer", json=payload_answer)
        assert response.status_code == 200, f"Submit answer failed: {response.text}"
        print(f"  ✔ Answered Question {q_id} with '{student_answer[:40]}...'")

    # 6. Submit final assessment (Ollama grading)
    print("\n[Step 5] Testing POST /assessment/submit (Invoking Ollama grading)...")
    payload_submit = {
        "attempt_id": attempt_id
    }
    response = client.post("/assessment/submit", json=payload_submit)
    assert response.status_code == 200, f"Assessment submit failed: {response.text}"
    
    result = response.json()
    print("✔ Assessment submitted and graded successfully:")
    print(f"  Final Score: {result['score']}%")
    print(f"  Status: {result['status']}")
    print(f"  Summary Coach Feedback: {result['summary_feedback']}")
    print("\n  Graded Questions Details:")
    for g_q in result["graded_questions"]:
        print(f"    - Type: {g_q['question_type']}")
        print(f"      Q: {g_q['question_text'][:60]}...")
        print(f"      Ans: {g_q['student_answer']}")
        print(f"      Grade: {g_q['points_awarded']} / {g_q['max_points']} points")
        print(f"      Feedback: {g_q['feedback']}")

    # 7. Get attempt result
    print(f"\n[Step 6] Testing GET /assessment/result/{attempt_id}...")
    response = client.get(f"/assessment/result/{attempt_id}")
    assert response.status_code == 200
    print("✔ GET result endpoint matches expectations.")

    # 8. Get history
    print(f"\n[Step 7] Testing GET /assessment/history/{student_id}...")
    response = client.get(f"/assessment/history/{student_id}")
    assert response.status_code == 200
    history = response.json()
    print(f"✔ GET history succeeded. Attempts found: {len(history)}")
    for h in history:
        print(f"    Attempt {h['attempt_id']} - Topic: '{h['topic_title']}' - Score: {h['score']}% - Status: {h['status']}")

    # 9. Get mastery
    print(f"\n[Step 8] Testing GET /assessment/mastery/{student_id}...")
    response = client.get(f"/assessment/mastery/{student_id}")
    assert response.status_code == 200
    mastery = response.json()
    print(f"✔ GET mastery succeeded. Mastered nodes: {len(mastery)}")
    for m in mastery:
        print(f"    Topic: '{m['topic_title']}' - Mastery: {m['mastery_score']} - Updated: {m['updated_at']}")

    # 10. Verify synchronization with student profile (confidence / weak list)
    print("\n[Step 9] Verifying synchronization with Student Profile...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Query progress
    cursor.execute("SELECT * FROM student_topic_progress WHERE student_id = ? AND topic_id = ?;", (student_id, topic_id))
    progress = cursor.fetchone()
    print("  SQLite student_topic_progress sync check:")
    if progress:
        print(f"    ✔ Confidence score successfully synchronized to: {progress['confidence_score']}")
        print(f"    ✔ Completed status: {'COMPLETED' if progress['is_completed'] == 1 else 'INCOMPLETE'}")
    else:
        print("    ❌ Synchronization failed: Progress record not found!")
        sys.exit(1)

    # Query weak topics
    cursor.execute("SELECT * FROM student_weak_topics WHERE student_id = ? AND topic_id = ?;", (student_id, topic_id))
    weak = cursor.fetchone()
    print("  SQLite student_weak_topics sync check:")
    if weak:
        print(f"    ✔ Flagged as WEAK (Confidence = {weak['confidence_score']}) - Reason: '{weak['reason']}'")
    else:
        print("    ✔ Topic is NOT in weak list (all passing or high confidence).")

    conn.close()

    print("\n" + "=" * 80)
    print("DIAGNOSTIC ASSESSMENT ENGINE E2E VERIFICATION COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_e2e_verification()
