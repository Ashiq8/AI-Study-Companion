import unittest
import os
import sys
import sqlite3
import datetime

# Reconfigure stdout to UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from student.repository import StudentRepository
from roadmap.repository import RoadmapRepository
from assessment.repository import AssessmentRepository
from roadmap.planner import RoadmapPlanner
from roadmap.scheduler import RoadmapScheduler
from roadmap.recommender import RoadmapRecommender
from roadmap.optimizer import RoadmapOptimizer

class TestRoadmapEngine(unittest.TestCase):
    db_path = "test_roadmap.db"

    def setUp(self):
        # Clean up database files
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception:
            pass
            
        # Instantiate repositories
        self.student_repo = StudentRepository(self.db_path)
        self.roadmap_repo = RoadmapRepository(self.db_path)
        self.assessment_repo = AssessmentRepository(self.db_path)
        
        # Populate minimum schema for learning objects to satisfy foreign keys
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS learning_objects (
                id TEXT PRIMARY KEY,
                chapter_id TEXT,
                title TEXT,
                raw_text TEXT,
                difficulty TEXT,
                cognitive_load TEXT,
                estimated_minutes INTEGER,
                start_page INTEGER,
                end_page INTEGER,
                concept TEXT,
                skill TEXT,
                recommended_project TEXT,
                teaching_analogy TEXT
            );
            """
        )
        
        # Mock topics
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, estimated_minutes, concept, recommended_project, teaching_analogy)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            ("topic_1", "Matrices", "Beginner", 45, "Matrices addition", "Matrix Multiplier Project", "Mock analogy")
        )
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, estimated_minutes, concept, recommended_project, teaching_analogy)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            ("topic_2", "Vectors", "Beginner", 30, "Vector operations", "None", None)
        )
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, estimated_minutes, concept, recommended_project, teaching_analogy)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            ("topic_3", "Linear Systems", "Intermediate", 60, "Solving equations", "None", None)
        )
        conn.commit()
        conn.close()

        # Create student profile
        self.student_repo.create_student(
            s_id="student_1",
            name="Alice",
            email="alice@example.com",
            style="Hands-on",
            hours=2.0, # 120 minutes/day
            created_at="2026-07-24T10:00:00"
        )
        
        self.planner = RoadmapPlanner(self.db_path)
        self.scheduler = RoadmapScheduler()
        self.recommender = RoadmapRecommender(self.db_path)
        self.optimizer = RoadmapOptimizer(self.roadmap_repo)

    def tearDown(self):
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception:
            pass

    def test_roadmap_planner_filtering(self):
        """Verify planner ignores mastered topics and prioritizes weak ones."""
        student_id = "student_1"
        
        # 1. Master topic_1 (mastery = 0.90)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO mastery_scores (student_id, topic_id, mastery_score, updated_at) VALUES (?, ?, ?, ?);", (student_id, "topic_1", 0.9, "now"))
        
        # 2. Set topic_2 as weak
        cursor.execute("INSERT INTO student_weak_topics (student_id, topic_id, confidence_score, reason) VALUES (?, ?, ?, ?);", (student_id, "topic_2", 0.4, "Struggled in quiz"))
        conn.commit()
        conn.close()

        # Generate sequence
        plan = self.planner.plan_sequence(student_id)
        
        # Should have skipped topic_1 (mastered). Remaining should be topic_2 and topic_3
        self.assertEqual(len(plan), 2)
        self.assertEqual(plan[0]["topic_id"], "topic_2")
        self.assertIn("weak topic", plan[0]["reason"])
        self.assertEqual(plan[1]["topic_id"], "topic_3")

    def test_roadmap_scheduler_day_packing(self):
        """Verify scheduler packs durations into consecutive dates using study hours limit."""
        # Setup: topic_1 (45 min), topic_2 (30 min), topic_3 (60 min)
        planned = [
            {"topic_id": "topic_1", "title": "Matrices", "estimated_minutes": 45, "reason": "Reason 1"},
            {"topic_id": "topic_2", "title": "Vectors", "estimated_minutes": 30, "reason": "Reason 2"},
            {"topic_id": "topic_3", "title": "Linear Systems", "estimated_minutes": 60, "reason": "Reason 3"}
        ]
        
        today = datetime.date.today()
        tomorrow = today + datetime.timedelta(days=1)
        
        # Daily hours = 2.0 (120 minutes)
        # Day 1 budget = 120 min. topic_1 (45) + topic_2 (30) = 75 <= 120 -> Day 1
        # topic_3 (60) + 75 = 135 > 120 -> Day 2 (tomorrow)
        scheduled = self.scheduler.schedule_items(planned, 2.0, start_date=today)
        
        self.assertEqual(len(scheduled), 3)
        self.assertEqual(scheduled[0]["target_date"], today.strftime("%Y-%m-%d"))
        self.assertEqual(scheduled[1]["target_date"], today.strftime("%Y-%m-%d"))
        self.assertEqual(scheduled[2]["target_date"], tomorrow.strftime("%Y-%m-%d"))

    def test_roadmap_recommender_hands_on(self):
        """Verify recommender maps styles matching student preferences."""
        # For topic_1: Matrix Multiplier Project is recommended
        rec_style = self.recommender.recommend_style("topic_1", "Hands-on")
        self.assertIn("Hands-on Lab", rec_style)
        self.assertIn("Matrix Multiplier Project", rec_style)

    def test_roadmap_optimizer_calendar_shifts(self):
        """Verify optimizer shifts future tasks forward/backward if deadline shifts."""
        student_id = "student_1"
        r_id = "rm_test"
        
        # Create roadmap and items
        self.roadmap_repo.create_roadmap(r_id, student_id, None, 1, "created_at")
        
        today = datetime.date.today()
        tomorrow_str = (today + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        day_after_str = (today + datetime.timedelta(days=2)).strftime("%Y-%m-%d")
        
        # item 1 scheduled for tomorrow
        self.roadmap_repo.save_roadmap_item("ri_1", r_id, "topic_1", 1, tomorrow_str, "Unlocked", 45, "style", "reason")
        # item 2 scheduled for day after tomorrow
        self.roadmap_repo.save_roadmap_item("ri_2", r_id, "topic_2", 2, day_after_str, "Unlocked", 30, "style", "reason")

        # Mark ri_1 completed today (1 day early!)
        today_str = today.strftime("%Y-%m-%d")
        self.roadmap_repo.update_item_status("ri_1", "Completed")
        self.roadmap_repo.save_progress(student_id, "ri_1", 45, today_str)

        # Trigger optimization
        self.optimizer.optimize_schedule(student_id, "ri_1", today_str)

        # Check shifts: ri_2 should be shifted forward by -1 day (should now be scheduled for tomorrow)
        items = self.roadmap_repo.get_roadmap_items(r_id)
        self.assertEqual(items[1]["id"], "ri_2")
        self.assertEqual(items[1]["target_date"], tomorrow_str)

if __name__ == "__main__":
    unittest.main()
