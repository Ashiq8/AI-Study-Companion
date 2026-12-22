import unittest
import os
import sys
import sqlite3
import datetime

# Reconfigure stdout to UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from student.repository import StudentRepository
from revision.repository import RevisionRepository
from revision.engine import SM2Engine
from revision.generator import RevisionGenerator

class MockModel:
    explanation = "Mock explanation."
    analogy = "Mock analogy."
    example = "Mock example."
    practice_question = "Mock question?"
    suggested_next_step = "Mock next step."

class MockQuizEngine:
    def generate_practice_question(self, student_id: str, topic_id: str):
        return {"question_text": "Mock practice?", "question_type": "MCQ", "choices": ["A", "B"], "correct_answer": "A"}

class MockExplainEngine:
    def generate_topic_explanation(self, student_id: str, topic_id: str):
        return MockModel()

class TestRevisionEngine(unittest.TestCase):
    db_path = "test_revision.db"

    def setUp(self):
        # Clean up database files
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception:
            pass
            
        # Instantiate repositories
        self.student_repo = StudentRepository(self.db_path)
        self.revision_repo = RevisionRepository(self.db_path)
        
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
                outcome TEXT,
                recommended_project TEXT,
                teaching_analogy TEXT
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS student_completed_los (
                student_id TEXT NOT NULL,
                lo_id TEXT NOT NULL,
                completion_date TEXT,
                PRIMARY KEY (student_id, lo_id)
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS student_weak_topics (
                student_id TEXT,
                topic_id TEXT,
                confidence_score REAL,
                reason TEXT
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS mastery_scores (
                student_id TEXT,
                topic_id TEXT,
                mastery_score REAL,
                updated_at TEXT,
                PRIMARY KEY (student_id, topic_id)
            );
            """
        )
        
        # Mock topics
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, estimated_minutes, concept, recommended_project, teaching_analogy)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            ("topic_1", "Matrices", "Beginner", 45, "Matrices addition", "Matrix Multiplier Project", "Think of a grid")
        )
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, estimated_minutes, concept, recommended_project, teaching_analogy)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            ("topic_2", "Vectors", "Beginner", 30, "Vector operations", "None", "Think of arrows")
        )
        cursor.execute(
            """
            INSERT INTO student_completed_los (student_id, lo_id, completion_date)
            VALUES (?, ?, ?);
            """,
            ("student_1", "topic_1", "2026-07-24")
        )
        cursor.execute(
            """
            INSERT INTO student_completed_los (student_id, lo_id, completion_date)
            VALUES (?, ?, ?);
            """,
            ("student_1", "topic_2", "2026-07-24")
        )
        conn.commit()
        conn.close()

        # Create student profile
        self.student_repo.create_student(
            s_id="student_1",
            name="Alice",
            email="alice@example.com",
            style="Hands-on",
            hours=2.0,
            created_at="2026-07-24T10:00:00"
        )
        
        self.generator = RevisionGenerator(self.db_path)
        self.generator.quiz_engine = MockQuizEngine()
        self.generator.explain_engine = MockExplainEngine()

    def tearDown(self):
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception:
            pass

    def test_sm2_algorithm(self):
        """Verify that SM-2 computes scheduled interval and Ease Factor increments correctly."""
        # Quality 5 (Perfect recall)
        ef_1, int_1, rep_1 = SM2Engine.calculate_next_review(2.5, 1, 0, 5)
        self.assertEqual(rep_1, 1)
        self.assertEqual(int_1, 1)
        self.assertGreater(ef_1, 2.5)

        # Repetition 1 to 2
        ef_2, int_2, rep_2 = SM2Engine.calculate_next_review(ef_1, int_1, rep_1, 5)
        self.assertEqual(rep_2, 2)
        self.assertEqual(int_2, 6)

        # Repetition 2 to 3
        ef_3, int_3, rep_3 = SM2Engine.calculate_next_review(ef_2, int_2, rep_2, 5)
        self.assertEqual(rep_3, 3)
        self.assertEqual(int_3, int(round(6 * ef_2)))

        # Quality 2 (Failure to recall)
        ef_fail, int_fail, rep_fail = SM2Engine.calculate_next_review(2.5, 6, 3, 2)
        self.assertEqual(rep_fail, 0)
        self.assertEqual(int_fail, 1)
        self.assertLess(ef_fail, 2.5)

    def test_memory_retention_index(self):
        """Verify memory retention score calculation using elapsed days decay."""
        today_str = "2026-07-24"
        
        # 0 days elapsed -> 100% retention
        ret_1 = SM2Engine.calculate_retention(today_str, 5, today_str)
        self.assertAlmostEqual(ret_1, 1.0)

        # 5 days elapsed for Strength (Interval) = 5 -> e^-1 = ~36.8% retention
        five_days_later_str = "2026-07-29"
        ret_2 = SM2Engine.calculate_retention(today_str, 5, five_days_later_str)
        self.assertAlmostEqual(ret_2, 0.3678794, places=5)

    def test_revision_generation_and_adaptation(self):
        """Verify generator initializes schedules and adapts layout to mastery."""
        student_id = "student_1"
        
        # Generate schedules
        self.generator.generate_review_schedule(student_id)
        
        # Schedules should be created for both completed topics
        s1 = self.revision_repo.get_schedule(student_id, "topic_1")
        s2 = self.revision_repo.get_schedule(student_id, "topic_2")
        self.assertIsNotNone(s1)
        self.assertIsNotNone(s2)
        self.assertEqual(s1["repetitions"], 0)
        self.assertEqual(s1["interval"], 1)

        # Mock mastery scores
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        # topic_1 -> High Mastery (0.9)
        cursor.execute("INSERT INTO mastery_scores (student_id, topic_id, mastery_score, updated_at) VALUES (?, ?, ?, ?);", (student_id, "topic_1", 0.9, "2026-07-24"))
        # topic_2 -> Medium Mastery (0.6)
        cursor.execute("INSERT INTO mastery_scores (student_id, topic_id, mastery_score, updated_at) VALUES (?, ?, ?, ?);", (student_id, "topic_2", 0.6, "2026-07-24"))
        conn.commit()
        conn.close()

        # Get daily queue
        queue = self.generator.get_today_queue(student_id)
        self.assertEqual(len(queue), 2)

        # Topic 1 (High Mastery) -> Adapted to Quick Quiz
        item_1 = [i for i in queue if i["topic_id"] == "topic_1"][0]
        self.assertEqual(item_1["difficulty_adapted"], "Quick Quiz")
        self.assertEqual(item_1["practice_question"]["question_text"], "Mock practice?")

        # Topic 2 (Medium Mastery) -> Adapted to Conceptual Review
        item_2 = [i for i in queue if i["topic_id"] == "topic_2"][0]
        self.assertEqual(item_2["difficulty_adapted"], "Conceptual Review")
        self.assertEqual(item_2["review_content"]["analogy"], "Mock analogy.")

if __name__ == "__main__":
    unittest.main()
