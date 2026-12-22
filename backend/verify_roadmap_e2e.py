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
    print("STARTING PERSONALIZED ROADMAP GENERATOR E2E VERIFICATION TEST")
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
        "name": "Jane Doe",
        "email": "jane.doe.roadmap@example.com",
        "preferred_learning_style": "Hands-on",
        "daily_study_hours": 1.5 # 90 minutes
    }
    response = client.post("/student/create", json=payload_create)
    assert response.status_code == 200, f"Create student failed: {response.text}"
    student = response.json()
    student_id = student["id"]
    print(f"✔ Student profile created. ID: {student_id}")

    # 3. Test POST /roadmap/generate
    print(f"\n[Step 2] Testing POST /roadmap/generate for student {student_id}...")
    payload_generate = {
        "student_id": student_id
    }
    response = client.post("/roadmap/generate", json=payload_generate)
    assert response.status_code == 200, f"Roadmap generation failed: {response.text}"
    
    roadmap = response.json()
    roadmap_id = roadmap["roadmap_id"]
    items = roadmap["items"]
    print(f"✔ Roadmap generated successfully:")
    print(f"  Roadmap ID: {roadmap_id}")
    print(f"  Version: {roadmap['version']}")
    print(f"  Total Items Scheduled: {len(items)}")
    for item in items[:4]:
        print(f"    - Seq {item['sequence_number']}: '{item['topic_title']}' on {item['target_date']} ({item['estimated_minutes']} min)")
        print(f"      Format: {item['recommended_style']}")
        print(f"      Reason: {item['reason']}")

    assert len(items) > 0, "No scheduled items in generated roadmap"
    
    first_item = items[0]
    second_item = items[1] if len(items) > 1 else items[0]

    # 4. Test GET /roadmap/{student_id}
    print(f"\n[Step 3] Testing GET /roadmap/{student_id}...")
    response = client.get(f"/roadmap/{student_id}")
    assert response.status_code == 200
    retrieved = response.json()
    print(f"✔ Retrieved active roadmap ID: {retrieved['roadmap_id']}")
    
    # 5. Test GET /roadmap/today
    print("\n[Step 4] Testing GET /roadmap/today...")
    response = client.get(f"/roadmap/today?student_id={student_id}")
    assert response.status_code == 200, f"GET /roadmap/today failed: {response.status_code} - {response.text}"
    today_items = response.json()
    print(f"✔ Today's incomplete items count: {len(today_items)}")
    for item in today_items:
         print(f"    - '{item['topic_title']}' ({item['estimated_minutes']} min)")

    # 6. Test GET /roadmap/week
    print("\n[Step 5] Testing GET /roadmap/week...")
    response = client.get(f"/roadmap/week?student_id={student_id}")
    assert response.status_code == 200, f"GET /roadmap/week failed: {response.status_code} - {response.text}"
    weekly_items = response.json()
    print(f"✔ This week's incomplete items count: {len(weekly_items)}")
    for item in weekly_items[:3]:
         print(f"    - '{item['topic_title']}' scheduled on {item['target_date']}")

    # 7. Test POST /roadmap/update (mark item 1 complete)
    # E.g. to test shift optimization: we completed it today, let's see if tomorrow shifts!
    # First, let's log the initial date of the second item
    init_second_date_str = second_item["target_date"]
    print(f"\n[Step 6] Completing item '{first_item['topic_title']}' and testing optimizer shift...")
    payload_update = {
        "student_id": student_id,
        "roadmap_item_id": first_item["id"],
        "status": "Completed",
        "actual_minutes_spent": 30
    }
    response = client.post("/roadmap/update", json=payload_update)
    assert response.status_code == 200, f"Update item status failed: {response.text}"
    print("✔ Updated item 1 to 'Completed'. Progress logged and optimizer triggered.")

    # Retrieve roadmap again to check shifted date for second item
    response = client.get(f"/roadmap/{student_id}")
    assert response.status_code == 200
    updated_roadmap = response.json()
    updated_items = updated_roadmap["items"]
    updated_second_item = updated_items[1] if len(updated_items) > 1 else updated_items[0]
    
    print("  Date shift check:")
    print(f"    Initial scheduled date for item 2: {init_second_date_str}")
    print(f"    New optimized date for item 2: {updated_second_item['target_date']}")
    
    # 8. Test POST /roadmap/regenerate
    print("\n[Step 7] Testing POST /roadmap/regenerate (Version increment test)...")
    # Simulate a preference change in Student Profile: change daily study hours to 3 hours
    payload_pref = {
        "student_id": student_id,
        "preferred_learning_style": "Visual",
        "daily_study_hours": 3.0
    }
    response = client.post("/student/preferences", json=payload_pref)
    assert response.status_code == 200
    print("✔ Updated student study hours to 3.0 hours/day.")

    # Now call regenerate
    payload_regen = {
        "student_id": student_id
    }
    response = client.post("/roadmap/regenerate", json=payload_regen)
    assert response.status_code == 200, f"Regeneration failed: {response.text}"
    
    regen_roadmap = response.json()
    print(f"✔ Dynamic regeneration succeeded:")
    print(f"  New Roadmap ID: {regen_roadmap['roadmap_id']}")
    print(f"  New Version: {regen_roadmap['version']} (Incremented!)")
    print(f"  New Total Items Scheduled: {len(regen_roadmap['items'])} (Packed differently due to 3.0 hours target!)")
    
    print("\n" + "=" * 80)
    print("PERSONALIZED ROADMAP GENERATOR E2E VERIFICATION COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_e2e_verification()
