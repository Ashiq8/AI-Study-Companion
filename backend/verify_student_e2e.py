import sys
import os
import sqlite3
from fastapi.testclient import TestClient

# Reconfigure stdout to UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from app.main import app

def run_e2e_verification():
    print("=" * 80)
    print("STARTING STUDENT PROFILE ENGINE E2E VERIFICATION TEST")
    print("=" * 80)

    db_path = "curriculum.db"
    if not os.path.exists(db_path):
        print(f"Error: SQLite database '{db_path}' not found.")
        print("Please run curriculum extraction first.")
        sys.exit(1)

    # 1. Instantiate TestClient
    client = TestClient(app)

    # 2. Get a valid topic ID from SQLite to associate with progress
    print("\n[Step 1] Fetching valid Topic IDs from SQLite...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM learning_objects ORDER BY id LIMIT 2;")
    topics = [dict(row) for row in cursor.fetchall()]
    conn.close()

    if not topics:
        print("Error: No learning objects found in database.")
        sys.exit(1)
        
    topic_1 = topics[0]
    topic_2 = topics[1] if len(topics) > 1 else topics[0]
    print(f"  Using '{topic_1['title']}' (ID: {topic_1['id']}) and '{topic_2['title']}' (ID: {topic_2['id']}) for E2E tests.")

    # 3. Create student profile
    print("\n[Step 2] Testing POST /student/create...")
    payload_create = {
        "name": "Jane Doe",
        "email": "jane.doe@example.com",
        "preferred_learning_style": "Reading",
        "daily_study_hours": 1.5
    }
    response = client.post("/student/create", json=payload_create)
    assert response.status_code == 200, f"Create failed: {response.text}"
    
    student = response.json()
    student_id = student["id"]
    print(f"✔ Student profile created successfully:")
    print(f"  ID: {student_id}")
    print(f"  Name: {student['name']}")
    print(f"  Email: {student['email']}")

    # 4. Get student profile
    print(f"\n[Step 3] Testing GET /student/{student_id}...")
    response = client.get(f"/student/{student_id}")
    assert response.status_code == 200
    print("✔ GET profile succeeded.")

    # 5. Update student profile
    print("\n[Step 4] Testing PUT /student/update...")
    payload_update = {
        "student_id": student_id,
        "name": "Jane Smith",
        "email": "jane.smith@example.com"
    }
    response = client.put("/student/update", json=payload_update)
    assert response.status_code == 200
    student_updated = response.json()
    print(f"✔ Update succeeded. New name: {student_updated['name']}, Email: {student_updated['email']}")

    # 6. Update student preferences
    print("\n[Step 5] Testing POST /student/preferences...")
    payload_pref = {
        "student_id": student_id,
        "preferred_learning_style": "Hands-on",
        "daily_study_hours": 2.0
    }
    response = client.post("/student/preferences", json=payload_pref)
    assert response.status_code == 200
    student_pref = response.json()
    print(f"✔ Preferences updated. Style: {student_pref['preferred_learning_style']}, Hours: {student_pref['daily_study_hours']}")

    # 7. Add learning goal
    print("\n[Step 6] Testing POST /student/goal...")
    payload_goal = {
        "student_id": student_id,
        "goal_text": "Complete FoodHub PRD study course",
        "target_date": "2026-08-15"
    }
    response = client.post("/student/goal", json=payload_goal)
    assert response.status_code == 200
    goal = response.json()
    print(f"✔ Goal created. Goal: '{goal['goal_text']}' (ID: {goal['id']})")

    # 8. Record progress (high confidence)
    print(f"\n[Step 7] Testing progress tracking for '{topic_1['title']}'...")
    payload_progress = {
        "student_id": student_id,
        "topic_id": topic_1["id"],
        "confidence_score": 0.85,
        "is_completed": True
    }
    response = client.post("/student/progress", json=payload_progress)
    assert response.status_code == 200
    print("✔ Recorded progress (high confidence).")

    # 9. Record progress (low confidence) -> weak topic test
    print(f"\n[Step 8] Testing progress tracking for '{topic_2['title']}' (low confidence)...")
    payload_progress_weak = {
        "student_id": student_id,
        "topic_id": topic_2["id"],
        "confidence_score": 0.45,
        "is_completed": True
    }
    response = client.post("/student/progress", json=payload_progress_weak)
    assert response.status_code == 200
    print("✔ Recorded progress (low confidence). Topic should be flagged as weak.")

    # 10. Record study session
    print("\n[Step 9] Testing POST /student/session...")
    payload_session = {
        "student_id": student_id,
        "topic_id": topic_1["id"],
        "duration_minutes": 45,
        "focus_score": 0.95
    }
    response = client.post("/student/session", json=payload_session)
    assert response.status_code == 200
    print("✔ Logged 45 minutes study session.")

    # 11. Record quiz attempt
    print("\n[Step 10] Testing POST /student/quiz...")
    payload_quiz = {
        "student_id": student_id,
        "topic_id": topic_1["id"],
        "score": 90.0,
        "total_questions": 10
    }
    response = client.post("/student/quiz", json=payload_quiz)
    assert response.status_code == 200
    print("✔ Logged quiz attempt (passed: 90.0%).")

    # 12. Query Student Dashboard
    print(f"\n[Step 11] Testing GET /student/dashboard/get?student_id={student_id}...")
    response = client.get(f"/student/dashboard/get?student_id={student_id}")
    assert response.status_code == 200, f"Dashboard query failed: {response.text}"
    
    data = response.json()
    print("✔ Dashboard overview successfully loaded:")
    print(f"  Completion Percentage: {data['overall_completion_percentage']}%")
    print(f"  Total Study Time: {data['total_study_time_minutes']} minutes")
    print(f"  Completed Topics Count: {data['completed_topics_count']}")
    print(f"  Weak Topics Count: {data['weak_topics_count']}")
    print(f"  Learning Goals Count: {len(data['learning_goals'])}")
    print(f"  Recommended next topics: {[t['title'] for t in data['next_unlocked_topics']]}")

    # 13. Query Student Analytics
    print(f"\n[Step 12] Testing GET /student/analytics/get?student_id={student_id}...")
    response = client.get(f"/student/analytics/get?student_id={student_id}")
    assert response.status_code == 200, f"Analytics query failed: {response.text}"
    
    data = response.json()
    print("✔ Analytics overview successfully loaded:")
    print(f"  Average Confidence: {data['average_confidence']}")
    print(f"  Completion Rate: {data['completion_rate']}%")
    print(f"  Quiz Attempts Count: {data['quiz_attempts_count']}")
    print(f"  Average Quiz Score: {data['average_quiz_score']}%")
    print(f"  Weak topics listed: {[wt['title'] for wt in data['weak_topics']]}")
    print(f"  Weak topics explanation: {[{wt['title']: wt['reason']} for wt in data['weak_topics']]}")
    print(f"  Study Time Distribution by Difficulty: {data['study_time_distribution_by_difficulty']}")

    print("\n" + "=" * 80)
    print("STUDENT PROFILE ENGINE E2E VERIFICATION COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_e2e_verification()
