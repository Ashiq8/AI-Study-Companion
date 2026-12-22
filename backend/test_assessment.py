import unittest
import os
import sys
import sqlite3

# Reconfigure stdout to UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from student.repository import StudentRepository
from student.progress_tracker import ProgressTracker
from assessment.repository import AssessmentRepository
from assessment.evaluator import AssessmentEvaluator
from assessment.mastery_engine import MasteryEngine
from assessment.adaptive_engine import AdaptiveAssessmentEngine

class MockLLMService:
    def __init__(self, response_text: str):
        self.response_text = response_text

    def generate(self, prompt: str) -> str:
        return self.response_text

class TestAssessmentEngine(unittest.TestCase):
    db_path = "test_assessment.db"

    def setUp(self):
        # Clean up database files
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
            
        # Instantiate repositories
        self.student_repo = StudentRepository(self.db_path)
        self.assessment_repo = AssessmentRepository(self.db_path)
        self.tracker = ProgressTracker(self.student_repo)
        
        # Populate minimum schema for books and learning objects to satisfy foreign keys
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id TEXT PRIMARY KEY,
                title TEXT,
                author TEXT
            );
            """
        )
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
                skill
            );
            """
        )
        # Mock book
        cursor.execute("INSERT INTO books (id, title, author) VALUES (?, ?, ?);", ("book_1", "Intro to ML", "Author A"))
        # Mock topics
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, cognitive_load, estimated_minutes, start_page, end_page, concept, skill)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            ("topic_1", "Matrices", "Beginner", "Medium", 30, 1, 5, "Math", "Linear Algebra")
        )
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, cognitive_load, estimated_minutes, start_page, end_page, concept, skill)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            ("topic_2", "Linear Regression", "Intermediate", "High", 45, 6, 10, "ML", "Fitting")
        )
        conn.commit()
        conn.close()

        # Create student profile
        self.student_profile = self.student_repo.create_student(
            s_id="student_1",
            name="Alice",
            email="alice@example.com",
            style="Reading",
            hours=1.5,
            created_at="2026-07-24T10:00:00"
        )
        
        self.mastery_engine = MasteryEngine(self.assessment_repo, self.student_repo, self.tracker)
        self.adaptive_engine = AdaptiveAssessmentEngine(self.assessment_repo)

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_assessment_evaluator_mcq(self):
        """Verify evaluator grades MCQs correctly by string matching."""
        evaluator = AssessmentEvaluator(MockLLMService("Good progress!"))
        
        questions = [
            {
                "id": "q1",
                "question_text": "What is the capital of France?",
                "question_type": "MCQ",
                "choices": ["Paris", "London", "Berlin", "Madrid"],
                "correct_answer": "Paris",
                "points": 1
            },
            {
                "id": "q2",
                "question_text": "Which option is correct?",
                "question_type": "MCQ",
                "choices": ["A", "B", "C", "D"],
                "correct_answer": "A",
                "points": 1
            }
        ]
        
        answers = [
            {"question_id": "q1", "student_answer": "Paris"}, # Correct
            {"question_id": "q2", "student_answer": "B"}      # Incorrect
        ]
        
        score, graded, feedback = evaluator.evaluate_attempt(questions, answers)
        self.assertEqual(score, 50.0) # 1 correct out of 2 (50%)
        self.assertEqual(graded[0]["points_awarded"], 1.0)
        self.assertEqual(graded[1]["points_awarded"], 0.0)

    def test_assessment_evaluator_free_text_llm(self):
        """Verify evaluator calls LLM for conceptual grading and parses response."""
        mock_response = '{"points_awarded": 1.5, "feedback": "Nice explanation but missed parameter limits."}'
        evaluator = AssessmentEvaluator(MockLLMService(mock_response))
        
        questions = [
            {
                "id": "q1",
                "question_text": "Explain Linear Regression.",
                "question_type": "Conceptual",
                "choices": None,
                "correct_answer": "A model describing linear relationship between features and target.",
                "points": 2
            }
        ]
        
        answers = [
            {"question_id": "q1", "student_answer": "Linear regression fits a straight line."}
        ]
        
        score, graded, feedback = evaluator.evaluate_attempt(questions, answers)
        self.assertEqual(score, 75.0) # 1.5 out of 2.0 is 75%
        self.assertEqual(graded[0]["points_awarded"], 1.5)
        self.assertEqual(graded[0]["feedback"], "Nice explanation but missed parameter limits.")

    def test_mastery_engine_updates_profile(self):
        """Verify mastery saves in assessment database, triggers student profile tracking, and updates weak list."""
        student_id = "student_1"
        topic_id = "topic_1"
        
        # Initially, topic_1 should not be in student progress
        progress_before = self.student_repo.get_topic_progress(student_id)
        self.assertEqual(len(progress_before), 0)

        # Update mastery to 80% (score = 80.0) -> mastery = 0.8
        self.mastery_engine.update_mastery(student_id, topic_id, 80.0, 5)
        
        # Verify mastery_scores table
        mastery_scores = self.assessment_repo.get_mastery_scores(student_id)
        self.assertEqual(len(mastery_scores), 1)
        self.assertEqual(mastery_scores[0]["topic_id"], topic_id)
        self.assertEqual(mastery_scores[0]["mastery_score"], 0.8)
        
        # Verify student progress (confidence updated to 0.8)
        progress_after = self.student_repo.get_topic_progress(student_id)
        self.assertEqual(len(progress_after), 1)
        self.assertEqual(progress_after[0]["confidence_score"], 0.8)
        self.assertEqual(progress_after[0]["is_completed"], 1)

        # Verify weak topics list -> should be empty since confidence (0.8) >= 0.6 and quiz score (80%) >= 70%
        weak_topics = self.student_repo.get_weak_topics(student_id)
        self.assertEqual(len(weak_topics), 0)

        # Now trigger a failed attempt (score = 50.0) -> mastery = 0.5
        self.mastery_engine.update_mastery(student_id, topic_id, 50.0, 5)
        
        # Verify mastery updated to 0.5
        mastery_scores_2 = self.assessment_repo.get_mastery_scores(student_id)
        self.assertEqual(mastery_scores_2[0]["mastery_score"], 0.5)

        # Verify flagged as weak topic in progress
        weak_topics_2 = self.student_repo.get_weak_topics(student_id)
        self.assertEqual(len(weak_topics_2), 1)
        self.assertEqual(weak_topics_2[0]["topic_id"], topic_id)

    def test_adaptive_recommender(self):
        """Verify adaptive recommendation correctly resolves next topic when knowledge graph is empty."""
        student_id = "student_1"
        
        # If knowledge graph cannot load, should gracefully fallback
        rec = self.adaptive_engine.recommend_next_assessment(student_id)
        self.assertIn(rec["recommendation_type"], ["Introductory", "Next Topic in Sequence", "Introductory Diagnostic"])
        if rec["recommendation_type"] == "Introductory":
            self.assertIsNone(rec["topic_id"])
        else:
            self.assertIsNotNone(rec["topic_id"])

if __name__ == "__main__":
    unittest.main()
