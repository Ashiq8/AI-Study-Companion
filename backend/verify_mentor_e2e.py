import sys
import os
import sqlite3
import uuid
from fastapi.testclient import TestClient

# Reconfigure standard output to UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from app.main import app

def run_e2e_verification():
    print("=" * 80)
    print("STARTING Socratic AI Mentor ENGINE E2E VERIFICATION TEST")
    print("=" * 80)

    db_path = "curriculum.db"
    if not os.path.exists(db_path):
        print(f"Error: SQLite database '{db_path}' not found.")
        print("Please run curriculum extraction first.")
        sys.exit(1)

    # 1. Instantiate TestClient
    client = TestClient(app)

    # 2. Get a valid topic ID from SQLite to associate with mentor context
    print("\n[Step 1] Fetching valid Topic IDs from SQLite...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM learning_objects LIMIT 1;")
    row = cursor.fetchone()
    conn.close()

    if not row:
        print("Error: No learning objects found in database.")
        sys.exit(1)
        
    topic_id = row["id"]
    topic_title = row["title"]
    print(f"  Using Topic: '{topic_title}' (ID: {topic_id})")

    # 3. Create student profile
    print("\n[Step 2] Creating a test student profile...")
    payload_create = {
        "name": "Jane Socratic",
        "email": "jane.socratic@example.com",
        "preferred_learning_style": "Reading",
        "daily_study_hours": 1.5
    }
    response = client.post("/student/create", json=payload_create)
    assert response.status_code == 200, f"Create student failed: {response.text}"
    student = response.json()
    student_id = student["id"]
    print(f"✔ Student profile created. ID: {student_id}")

    # Generate roadmap so we have milestones in context
    client.post("/roadmap/generate", json={"student_id": student_id})

    # 4. Test POST /mentor/explain
    print(f"\n[Step 3] Testing POST /mentor/explain (Socratic explanation for '{topic_title}')...")
    payload_explain = {
        "student_id": student_id,
        "topic_id": topic_id
    }
    response = client.post("/mentor/explain", json=payload_explain)
    assert response.status_code == 200, f"Explain failed: {response.text}"
    
    data = response.json()
    print("✔ Socratic Explanation Response structured successfully:")
    print(f"  Explanation: {data['explanation'][:160]}...")
    print(f"  Analogy: {data['analogy']}")
    print(f"  Example: {data['example'][:100]}...")
    print(f"  Practice Question: {data['practice_question']}")
    print(f"  Suggested Next Step: {data['suggested_next_step']}")

    # 5. Test POST /mentor/quiz
    print(f"\n[Step 4] Testing POST /mentor/quiz (Practice quiz question generation)...")
    payload_quiz = {
        "student_id": student_id,
        "topic_id": topic_id
    }
    response = client.post("/mentor/quiz", json=payload_quiz)
    assert response.status_code == 200, f"Quiz generation failed: {response.text}"
    
    quiz_data = response.json()
    print("✔ Generated practice question details:")
    print(f"  Q Text: {quiz_data['question_text']}")
    print(f"  Type: {quiz_data['question_type']}")
    print(f"  Choices: {quiz_data['choices']}")
    print(f"  Correct Answer Key: {quiz_data['correct_answer']}")

    # 6. Test POST /mentor/hint (Progressive Hints levels 1-4 validation)
    print("\n[Step 5] Testing progressive hints (POST /mentor/hint)...")
    q_id = f"test_q_{uuid.uuid4().hex}"
    q_text = "Write a function to perform matrix transpose."
    q_ans = "def transpose(m): return [list(x) for x in zip(*m)]"
    
    for level in range(1, 5):
        payload_hint = {
            "student_id": student_id,
            "question_id": q_id,
            "question_text": q_text,
            "correct_answer": q_ans
        }
        response = client.post("/mentor/hint", json=payload_hint)
        assert response.status_code == 200, f"Hint request level {level} failed: {response.text}"
        hint_data = response.json()
        print(f"  ✔ Hint Level {hint_data['hint_level']}: {hint_data['hint_text']}")
        print(f"    Final Solution Flag: {hint_data['is_final_solution']}")
        if level == 4:
            assert hint_data["is_final_solution"] == True
        else:
            assert hint_data["is_final_solution"] == False

    # 7. Test POST /mentor/chat (Standard conversation turn)
    print("\n[Step 6] Testing Socratic chat (POST /mentor/chat)...")
    payload_chat = {
        "student_id": student_id,
        "message_text": "I am having trouble understanding the core objectives of FoodHub.",
        "topic_id": topic_id
    }
    response = client.post("/mentor/chat", json=payload_chat)
    assert response.status_code == 200, f"Chat failed: {response.text}"
    chat_data = response.json()
    print("✔ Chat response generated successfully:")
    print(f"  Mentor Socratic explanation: {chat_data['explanation'][:160]}...")
    print(f"  Suggested task: {chat_data['practice_question']}")

    # 8. Test GET /mentor/session/{student_id}
    print(f"\n[Step 7] Testing GET /mentor/session/{student_id}...")
    response = client.get(f"/mentor/session/{student_id}")
    assert response.status_code == 200
    session_data = response.json()
    session_id = session_data["session_id"]
    print(f"✔ Active session found: {session_id}")
    print(f"  Total logged messages in session: {len(session_data['messages'])}")
    for m in session_data["messages"]:
        print(f"    - [{m['sender']}]: {m['message_text'][:60]}...")

    # 9. Test POST /mentor/review
    print("\n[Step 8] Testing POST /mentor/review (Session feedback & gap analysis)...")
    payload_review = {
        "student_id": student_id,
        "session_id": session_id
    }
    response = client.post("/mentor/review", json=payload_review)
    assert response.status_code == 200, f"Review failed: {response.text}"
    review_data = response.json()
    print(f"✔ Gap Analysis Coach Review:\n  '{review_data['review']}'")

    print("\n" + "=" * 80)
    print("AI MENTOR ENGINE E2E VERIFICATION COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_e2e_verification()
