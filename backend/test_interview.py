import unittest
import os
import sys
import sqlite3
import datetime

# Reconfigure stdout to UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from student.repository import StudentRepository
from interview.repository import InterviewRepository
from interview.adaptive_engine import InterviewAdaptiveEngine
from interview.evaluator import InterviewEvaluator
from interview.rubric_engine import InterviewRubricEngine
from interview.feedback_engine import InterviewFeedbackEngine
from interview.analytics import InterviewAnalytics
from interview.interview_generator import InterviewQuestionGenerator

class MockLLM:
    def __init__(self, response_text: str):
        self.response_text = response_text

    def generate(self, prompt: str) -> str:
        return self.response_text

class TestInterviewCoachEngine(unittest.TestCase):
    db_path = "test_interview.db"

    def setUp(self):
        # Clean up database files
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception:
            pass
            
        # Instantiate repositories
        self.student_repo = StudentRepository(self.db_path)
        self.interview_repo = InterviewRepository(self.db_path)
        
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
            CREATE TABLE IF NOT EXISTS revision_schedule (
                student_id TEXT,
                topic_id TEXT,
                ease_factor REAL,
                interval INTEGER,
                repetitions INTEGER,
                last_review_date TEXT,
                next_review_date TEXT,
                PRIMARY KEY(student_id, topic_id)
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS student_completed_los (
                student_id TEXT,
                lo_id TEXT,
                completion_date TEXT,
                PRIMARY KEY (student_id, lo_id)
            );
            """
        )
        
        # Mock topic
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, estimated_minutes, concept, recommended_project, teaching_analogy)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            ("topic_1", "Matrices", "Beginner", 45, "Matrices addition", "Matrix Multiplier Project", "Think of a grid")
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
        
        self.adaptive_engine = InterviewAdaptiveEngine(self.interview_repo)
        self.evaluator = InterviewEvaluator(MockLLM('{"technical_accuracy": 9.0, "communication": 8.0, "logical_thinking": 8.0, "problem_solving": 9.0, "confidence": 9.0, "completeness": 8.0, "overall_score": 8.5, "llm_feedback": "Perfect logic."}'))
        self.generator = InterviewQuestionGenerator(self.db_path, MockLLM('{"question_text": "Solve addition?", "expected_answer": "Sum matrix elements.", "rubric": "Grade accuracy."}'))
        self.feedback_engine = InterviewFeedbackEngine(self.interview_repo, llm_service=MockLLM('{"strengths": "OOP", "weaknesses": "DP", "recommended_topics": ["Dynamic Programming"], "mentor_comments": "Encouraging."}'))
        self.analytics = InterviewAnalytics(self.interview_repo)

    def tearDown(self):
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception:
            pass

    def test_difficulty_adaptation(self):
        """Verify difficulty updates dynamically on high/low scores."""
        session_id = "is_test_1"
        self.interview_repo.create_session(session_id, "student_1", "Technical Theory", "Medium", "2026-07-24")

        # Promotion: Score 8.5 (>= 7.5) -> Next difficulty: Hard
        next_diff = self.adaptive_engine.adapt_difficulty(session_id, 8.5)
        self.assertEqual(next_diff, "Hard")
        
        # Demotion: Score 3.0 (< 4.0) -> Next difficulty: Medium
        next_diff = self.adaptive_engine.adapt_difficulty(session_id, 3.0)
        self.assertEqual(next_diff, "Medium")

    def test_question_generation(self):
        """Verify question generation maps inputs and returns structured question objects."""
        q = self.generator.generate_question("student_1", "Technical Theory", "Medium")
        self.assertEqual(q["question_text"], "Solve addition?")
        self.assertEqual(q["difficulty"], "Medium")
        self.assertEqual(q["topic_id"], "topic_1")

    def test_rubric_scoring(self):
        """Verify evaluator parses scores correctly from LLM response schema."""
        res = self.evaluator.evaluate_response("Q", "Exp", "Ans", "Rubric", "Technical Theory")
        self.assertEqual(res["overall_score"], 8.5)
        self.assertEqual(res["technical_accuracy"], 9.0)
        self.assertEqual(res["communication"], 8.0)
        self.assertEqual(res["llm_feedback"], "Perfect logic.")

    def test_sqlite_persistence_and_feedback(self):
        """Verify feedback engine generates end reports and logs records in SQLite."""
        session_id = "is_test_1"
        self.interview_repo.create_session(session_id, "student_1", "Technical Theory", "Medium", "2026-07-24")
        
        self.interview_repo.save_question("q_1", session_id, "topic_1", "Q?", "Technical Theory", "Medium", "Expected", "Rubric")
        self.interview_repo.save_answer("a_1", "q_1", "Ans", "Feedback", 8.5, "2026-07-24")

        report = self.feedback_engine.generate_end_report(session_id)
        self.assertEqual(report["overall_score"], 8.5)
        self.assertEqual(report["strengths"], "OOP")
        self.assertEqual(report["weaknesses"], "DP")
        self.assertIn("Dynamic Programming", report["recommended_topics"])
        
        # Retrieve from DB to verify persistence
        feedback = self.interview_repo.get_feedback(session_id)
        self.assertIsNotNone(feedback)
        self.assertEqual(feedback["strengths"], "OOP")

    def test_interview_analytics(self):
        """Verify compile student analytics counts session lists and trends."""
        student_id = "student_1"
        self.interview_repo.create_session("is_1", student_id, "Technical Theory", "Medium", "2026-07-24")
        self.interview_repo.save_question("q_1", "is_1", "topic_1", "Q?", "Technical Theory", "Medium", "Expected", "Rubric")
        self.interview_repo.save_answer("a_1", "q_1", "Ans", "Feedback", 8.0, "2026-07-24")
        self.feedback_engine.generate_end_report("is_1")
        
        self.interview_repo.create_session("is_2", student_id, "Coding", "Hard", "2026-07-24")
        self.interview_repo.save_question("q_2", "is_2", "topic_1", "Q?", "Coding", "Hard", "Expected", "Rubric")
        self.interview_repo.save_answer("a_2", "q_2", "Ans", "Feedback", 9.0, "2026-07-24")
        self.feedback_engine.generate_end_report("is_2")

        stats = self.analytics.compile_student_analytics(student_id)
        self.assertEqual(stats["interview_count"], 2)
        self.assertEqual(stats["average_score"], 8.5)
        self.assertEqual(len(stats["recent_trend"]), 2)
        self.assertEqual(stats["recent_trend"], [8.0, 9.0])

if __name__ == "__main__":
    unittest.main()
