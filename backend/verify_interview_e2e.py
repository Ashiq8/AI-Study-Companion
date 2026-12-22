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
    print("STARTING ADAPTIVE AI INTERVIEW COACH E2E VERIFICATION TEST")
    print("=" * 80)

    db_path = "curriculum.db"
    if not os.path.exists(db_path):
        print(f"Error: SQLite database '{db_path}' not found.")
        print("Please run curriculum extraction first.")
        sys.exit(1)

    # 1. Instantiate TestClient
    client = TestClient(app)

    # 2. Create student profile
    print("\n[Step 1] Creating a test student profile...")
    payload_create = {
        "name": "Alex Interviewee",
        "email": "alex.interviewee@example.com",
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

    # 3. Start interview session
    print("\n[Step 2] Starting interview session (POST /interview/start)...")
    payload_start = {
        "student_id": student_id,
        "interview_type": "Technical Theory",
        "initial_difficulty": "Medium"
    }
    response = client.post("/interview/start", json=payload_start)
    assert response.status_code == 200, f"Start interview failed: {response.text}"
    sess = response.json()
    session_id = sess["session_id"]
    print(f"✔ Session started. ID: {session_id} | Type: {sess['interview_type']} | Difficulty: {sess['difficulty']}")

    # 4. Generate first question
    print("\n[Step 3] Fetching first adaptive question (POST /interview/question)...")
    response = client.post("/interview/question", json={"session_id": session_id})
    assert response.status_code == 200, f"Get question failed: {response.text}"
    q1 = response.json()
    q1_id = q1["question_id"]
    print(f"✔ Question Generated (ID: {q1_id} | Diff: {q1['difficulty']}):")
    print(f"  Question Text: '{q1['question_text']}'")

    # 5. Fetch hint for first question
    print("\n[Step 4] Requesting mentor hint for question (POST /interview/hint)...")
    response = client.post("/interview/hint", json={"session_id": session_id, "question_id": q1_id})
    assert response.status_code == 200, f"Get hint failed: {response.text}"
    hint_data = response.json()
    print(f"✔ Hint Level {hint_data['hint_level']} served:")
    print(f"  Hint Text: '{hint_data['hint_text']}'")

    # 6. Submit strong answer to first question (triggers promotion)
    print("\n[Step 5] Submitting strong answer (POST /interview/answer)...")
    payload_ans1 = {
        "session_id": session_id,
        "question_id": q1_id,
        "student_answer": "Matrices addition is calculated by adding elements from matching row and column coordinates. It requires both matrices to have matching row and column dimensions. It has linear time complexity of O(M * N) where M and N represent the row and column sizes respectively."
    }
    response = client.post("/interview/answer", json=payload_ans1)
    assert response.status_code == 200, f"Submit answer 1 failed: {response.text}"
    ans1_eval = response.json()
    print("✔ Evaluation complete:")
    print(f"  Score: {ans1_eval['score']}/10")
    print(f"  LLM Feedback: {ans1_eval['feedback'][:160]}...")
    print(f"  Adaptive Next Difficulty: {ans1_eval['next_difficulty']}")
    print(f"  Sub-Scores: {ans1_eval['rubric_scores']}")

    # 7. Generate second question (should be at the promoted difficulty)
    print("\n[Step 6] Fetching second adaptive question (POST /interview/question)...")
    response = client.post("/interview/question", json={"session_id": session_id})
    assert response.status_code == 200, f"Get question 2 failed: {response.text}"
    q2 = response.json()
    q2_id = q2["question_id"]
    print(f"✔ Second Question Generated (ID: {q2_id} | Diff: {q2['difficulty']}):")
    print(f"  Question Text: '{q2['question_text']}'")

    # 8. Submit weak answer to second question (triggers demotion)
    print("\n[Step 7] Submitting weak answer to trigger difficulty demotion (POST /interview/answer)...")
    payload_ans2 = {
        "session_id": session_id,
        "question_id": q2_id,
        "student_answer": "I don't know the complete concept, maybe it is just a list of items."
    }
    response = client.post("/interview/answer", json=payload_ans2)
    assert response.status_code == 200, f"Submit answer 2 failed: {response.text}"
    ans2_eval = response.json()
    print("✔ Evaluation complete:")
    print(f"  Score: {ans2_eval['score']}/10")
    print(f"  Adaptive Next Difficulty: {ans2_eval['next_difficulty']}")

    # 9. Conclude Interview and generate report
    print("\n[Step 8] Ending interview and generating report (POST /interview/end)...")
    response = client.post("/interview/end", json={"session_id": session_id})
    assert response.status_code == 200, f"End interview failed: {response.text}"
    report = response.json()
    print("✔ Interview ended. Report summary:")
    print(f"  Overall Score: {report['overall_score']:.1f}/10")
    print(f"  Strengths: {report['strengths'][:150]}...")
    print(f"  Weaknesses: {report['weaknesses'][:150]}...")
    print(f"  Recommended Topics: {report['recommended_topics']}")
    print(f"  Mentor Comments: {report['mentor_comments']}")

    # 10. Fetch interview history
    print(f"\n[Step 9] Retrieving student interview history (GET /interview/history/{student_id})...")
    response = client.get(f"/interview/history/{student_id}")
    assert response.status_code == 200
    history = response.json()
    print(f"✔ Retrieved {len(history)} sessions in history. Last status: {history[0]['status']}")

    # 11. Fetch student interview analytics
    print(f"\n[Step 10] Retrieving student interview analytics (GET /interview/analytics/{student_id})...")
    response = client.get(f"/interview/analytics/{student_id}")
    assert response.status_code == 200
    analytics = response.json()
    print("✔ Performance sub-scores analytics retrieved successfully:")
    print(f"  Avg Score: {analytics['average_score']:.1f}")
    print(f"  Communication: {analytics['communication_score']:.1f} | Technical: {analytics['technical_score']:.1f}")
    print(f"  Problem Solving: {analytics['problem_solving_score']:.1f} | Confidence: {analytics['confidence_score']:.1f}")

    print("\n" + "=" * 80)
    print("ADAPTIVE AI INTERVIEW COACH E2E VERIFICATION COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_e2e_verification()
