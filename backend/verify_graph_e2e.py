import sys
import os
import sqlite3
from fastapi.testclient import TestClient

# Reconfigure standard output to UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from app.main import app

def run_e2e_verification():
    print("=" * 80)
    print("STARTING KNOWLEDGE GRAPH E2E VERIFICATION TEST")
    print("=" * 80)

    db_path = "curriculum.db"
    if not os.path.exists(db_path):
        print(f"Error: SQLite database '{db_path}' not found.")
        print("Please make sure the Curriculum Extraction test run has run first.")
        sys.exit(1)

    # Instantiate TestClient
    client = TestClient(app)

    # 1. Test GET /graph/analyze
    print("\n[Step 1] Testing GET /graph/analyze...")
    response = client.get("/graph/analyze")
    assert response.status_code == 200, f"Failed GET /graph/analyze: {response.text}"
    
    data = response.json()
    print("✔ Graph Analysis succeeded:")
    print(f"  Total Nodes (Topics): {data['total_nodes']}")
    print(f"  Total Edges (Prerequisites): {data['total_edges']}")
    print(f"  Is Acyclic: {data['is_acyclic']}")
    print(f"  Global Topological Learning Order: {data['topological_order']}")
    
    # 2. Get a valid topic ID from SQLite to run tests
    print("\n[Step 2] Querying SQLite for a valid Topic ID...")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM learning_objects LIMIT 3;")
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("Error: No learning objects found in curriculum.db.")
        sys.exit(1)

    test_topic = rows[0]
    test_id = test_topic["id"]
    test_title = test_topic["title"]
    print(f"✔ Selected test topic: '{test_title}' (ID: {test_id})")

    # 3. Test GET /graph/topic/{id}
    print(f"\n[Step 3] Testing GET /graph/topic/{test_id}...")
    response = client.get(f"/graph/topic/{test_id}")
    assert response.status_code == 200, f"Failed GET /graph/topic: {response.text}"
    
    data = response.json()
    print(f"✔ Topic details retrieved successfully for '{test_title}':")
    print(f"  Concept: {data['topic']['concept']}")
    print(f"  Skill: {data['topic']['skill']}")
    print(f"  Direct Prerequisites: {[p['title'] for p in data['direct_prerequisites']]}")
    print(f"  Direct Unlocks: {[u['title'] for u in data['direct_unlocks']]}")
    print(f"  All Transitive Prerequisites (Topological): {[p['title'] for p in data['all_transitive_prerequisites']]}")
    print(f"  All Transitive Unlocks (Topological): {[u['title'] for u in data['all_transitive_unlocks']]}")

    # 4. Test GET /graph/path/{id}
    print(f"\n[Step 4] Testing GET /graph/path/{test_id}...")
    response = client.get(f"/graph/path/{test_id}")
    assert response.status_code == 200, f"Failed GET /graph/path: {response.text}"
    
    data = response.json()
    print("✔ Learning path generated successfully:")
    print(f"  Target: {data['target_topic_title']}")
    print(f"  Estimated Total Minutes: {data['estimated_total_minutes']}")
    print(f"  Recommended study path order: {[t['title'] for t in data['path']]}")

    # 5. Test GET /graph/next
    print("\n[Step 5] Testing GET /graph/next (Adaptive unlocked recommendations)...")
    # Mark the first few topics in the topological order as completed to see what unlocks
    # Let's query GET /graph/next without completed list
    response = client.get("/graph/next")
    assert response.status_code == 200, f"Failed GET /graph/next: {response.text}"
    data_empty = response.json()
    print(f"  With 0 completed topics, unlocked are: {[t['title'] for t in data_empty['unlocked_topics']]}")
    
    # Take the first unlocked topic and mark it as completed
    if data_empty['unlocked_topics']:
        completed_id = data_empty['unlocked_topics'][0]['id']
        completed_title = data_empty['unlocked_topics'][0]['title']
        response = client.get(f"/graph/next?completed_ids={completed_id}")
        assert response.status_code == 200
        data_completed = response.json()
        print(f"  With '{completed_title}' completed, next unlocked are: {[t['title'] for t in data_completed['unlocked_topics']]}")

    print("\n" + "=" * 80)
    print("KNOWLEDGE GRAPH E2E VERIFICATION COMPLETED SUCCESSFULLY!")
    print("=" * 80)

if __name__ == "__main__":
    run_e2e_verification()
