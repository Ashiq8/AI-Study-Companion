import sys
import os
import sqlite3
import datetime
from fastapi.testclient import TestClient

# Reconfigure standard output to UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from app.main import app

def run_e2e_verification():
    print("=" * 80)
    print("STARTING SPACED REPETITION REVISION ENGINE E2E VERIFICATION TEST")
    print("=" * 80)

    db_path = "curriculum.db"
    if not os.path.exists(db_path):
        print(f"Error: SQLite database '{db_path}' not found.")
        print("Please run curriculum extraction first.")
        sys.exit(1)

    # 1. Instantiate TestClient
    client = TestClient(app)

    # 2. Get a valid topic ID from SQLite to associate with revision context
    print("\n[Step 1] Fetching valid Topic IDs from SQLite...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM learning_objects LIMIT 2;")
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("Error: No learning objects found in database.")
        sys.exit(1)
        
    topic_1 = rows[0]["id"]
    title_1 = rows[0]["title"]
    print(f"  Available Topic: '{title_1}' (ID: {topic_1})")

    # 3. Create student profile
    print("\n[Step 2] Creating a test student profile...")
    payload_create = {
        "name": "Jane SM2",
        "email": "jane.sm2@example.com",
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
    # Set a mastery score (e.g. 0.85) to trigger "Quick Quiz" adaptation
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO mastery_scores (student_id, topic_id, mastery_score, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(student_id, topic_id) DO UPDATE SET mastery_score = excluded.mastery_score;
        """,
        (student_id, topic_1, 0.85, datetime.date.today().strftime("%Y-%m-%d"))
    )
    conn.commit()
    conn.close()

    # 4. Test POST /revision/generate
    print(f"\n[Step 3] Generating revision schedule (POST /revision/generate)...")
    response = client.post(f"/revision/generate?student_id={student_id}")
    assert response.status_code == 200, f"Generate failed: {response.text}"
    print(f"✔ Revision schedules initialized: {response.json()}")

    # 5. Test GET /revision/today
    print(f"\n[Step 4] Retrieving daily review queue (GET /revision/today)...")
    response = client.get(f"/revision/today?student_id={student_id}")
    assert response.status_code == 200, f"Today's queue failed: {response.text}"
    queue = response.json()
    print(f"✔ Due reviews count today: {len(queue)}")
    
    if queue:
        item = queue[0]
        print(f"  ✔ Topic: '{item['topic_title']}'")
        print(f"    Difficulty Adapted: {item['difficulty_adapted']}")
        print(f"    Content Type: {list(item['review_content'].keys())}")
        print(f"    Practice Question: {item['practice_question'].get('question_text', 'None')}")
        target_topic_id = item["topic_id"]
    else:
        target_topic_id = topic_1

    # 6. Test POST /revision/complete
    print(f"\n[Step 5] Completing a review task with Quality 4 (POST /revision/complete)...")
    payload_complete = {
        "student_id": student_id,
        "topic_id": target_topic_id,
        "quality_score": 4, # Correct with hesitation
        "actual_minutes_spent": 8,
        "student_answer": "Model answers details.",
        "is_correct": True
    }
    response = client.post("/revision/complete", json=payload_complete)
    assert response.status_code == 200, f"Complete failed: {response.text}"
    comp_data = response.json()
    print("✔ Complete review accepted and calculations updated:")
    print(f"  New Ease Factor: {comp_data['new_ease_factor']}")
    print(f"  New Interval (days): {comp_data['new_interval']}")
    print(f"  Next Scheduled Review Date: {comp_data['next_review_date']}")

    # 7. Test GET /revision/history
    print(f"\n[Step 6] Retrieving revision logs history (GET /revision/history)...")
    response = client.get(f"/revision/history?student_id={student_id}")
    assert response.status_code == 200, f"History failed: {response.text}"
    history = response.json()
    print(f"✔ Completed items history count: {len(history)}")
    for log in history:
        print(f"    - Date: {log['review_date']} | Topic: '{log['topic_title']}' | Adapted: {log['difficulty_adapted']} | Quality Score: {log['quality_score']}")

    # 8. Test GET /revision/upcoming
    print(f"\n[Step 7] Retrieving scheduled future revision milestones (GET /revision/upcoming)...")
    response = client.get(f"/revision/upcoming?student_id={student_id}")
    assert response.status_code == 200, f"Upcoming schedules failed: {response.text}"
    upcoming = response.json()
    print(f"✔ Scheduled upcoming revision milestones: {len(upcoming)}")
    for up in upcoming:
        print(f"    - Next review: {up['next_review_date']} | Reps: {up['repetitions']} | EF: {up['ease_factor']} | Topic: '{up['topic_title']}'")

    print("\n" + "=" * 80)
    print("SPACED REPETITION REVISION ENGINE E2E VERIFICATION COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_e2e_verification()
