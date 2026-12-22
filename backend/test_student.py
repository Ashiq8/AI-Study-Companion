import unittest
import os
import sys
import sqlite3

# Reconfigure stdout to UTF-8 to prevent console encode crashes on Windows
sys.stdout.reconfigure(encoding='utf-8')

from student.repository import StudentRepository
from student.profile_service import StudentProfileService
from student.progress_tracker import ProgressTracker
from student.analytics import StudentAnalytics

class TestStudentEngine(unittest.TestCase):
    db_path = "test_student.db"

    def setUp(self):
        # Ensure fresh database for each test
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
            
        # Create standard tables and insert a mock learning object to satisfy foreign keys
        self.repo = StudentRepository(self.db_path)
        
        # Populate mock learning objects to support progress foreign key tests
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
                skill TEXT
            );
            """
        )
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, cognitive_load, estimated_minutes, start_page, end_page, concept, skill)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            ("topic_1", "Intro to Python", "Beginner", "Low", 30, 1, 5, "Coding", "Scripting")
        )
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, cognitive_load, estimated_minutes, start_page, end_page, concept, skill)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            ("topic_2", "Linear Algebra", "Intermediate", "High", 45, 6, 10, "Math", "Matrices")
        )
        conn.commit()
        conn.close()

        self.profile_service = StudentProfileService(self.repo)
        self.tracker = ProgressTracker(self.repo)
        self.analytics = StudentAnalytics(self.repo)

    def tearDown(self):
        # Cleanup test DB file
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_profile_creation_and_update(self):
        """Verify student profiles, goals, and preferences are created and updated correctly."""
        # Create profile
        profile = self.profile_service.create_profile(
            name="Alice",
            email="alice@example.com",
            preferred_learning_style="Visual",
            daily_study_hours=2.5
        )
        self.assertEqual(profile.name, "Alice")
        self.assertEqual(profile.email, "alice@example.com")
        self.assertEqual(profile.preferred_learning_style, "Visual")
        self.assertEqual(profile.daily_study_hours, 2.5)

        # Retrieve profile
        retrieved = self.profile_service.get_profile(profile.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "Alice")

        # Update profile info
        updated = self.profile_service.update_profile(profile.id, "Alice Smith", "alice.smith@example.com")
        self.assertEqual(updated.name, "Alice Smith")
        self.assertEqual(updated.email, "alice.smith@example.com")

        # Update preferences
        pref_updated = self.profile_service.update_preferences(profile.id, "Hands-on", 1.5)
        self.assertEqual(pref_updated.preferred_learning_style, "Hands-on")
        self.assertEqual(pref_updated.daily_study_hours, 1.5)

        # Add goal
        goal = self.profile_service.add_goal(profile.id, "Master Linear Regression", "2026-08-30")
        self.assertIsNotNone(goal)
        self.assertEqual(goal.goal_text, "Master Linear Regression")
        self.assertEqual(goal.status, "Pending")
        
        # Verify goals list
        profile_with_goals = self.profile_service.get_profile(profile.id)
        self.assertEqual(len(profile_with_goals.goals), 1)
        self.assertEqual(profile_with_goals.goals[0].goal_text, "Master Linear Regression")

    def test_progress_tracking_and_weakness_rules(self):
        """Verify topic progress, sessions, and quizzes, checking weak topic transition rules."""
        profile = self.profile_service.create_profile("Bob", "bob@example.com")
        student_id = profile.id
        
        # 1. Track topic progress with high confidence (0.8) -> should NOT be flagged as weak
        self.tracker.track_topic_progress(student_id, "topic_1", 0.8, True)
        weak_topics = self.repo.get_weak_topics(student_id)
        self.assertEqual(len(weak_topics), 0, "Topic should not be flagged weak with 0.8 confidence")

        # 2. Track topic progress with low confidence (0.5) -> should be flagged weak
        self.tracker.track_topic_progress(student_id, "topic_2", 0.5, True)
        weak_topics = self.repo.get_weak_topics(student_id)
        self.assertEqual(len(weak_topics), 1)
        self.assertEqual(weak_topics[0]["topic_id"], "topic_2")
        self.assertIn("Low confidence", weak_topics[0]["reason"])

        # 3. Increase confidence for topic_2 to 0.7 -> should be unflagged (removed from weak list)
        self.tracker.track_topic_progress(student_id, "topic_2", 0.7, True)
        weak_topics = self.repo.get_weak_topics(student_id)
        self.assertEqual(len(weak_topics), 0, "Weak topic should be removed when confidence rises")

        # 4. Fail a quiz for topic_1 (score 60.0) -> should be flagged weak despite confidence
        self.tracker.track_quiz_attempt(student_id, "topic_1", 60.0, 10)
        weak_topics = self.repo.get_weak_topics(student_id)
        self.assertEqual(len(weak_topics), 1)
        self.assertEqual(weak_topics[0]["topic_id"], "topic_1")
        self.assertIn("Low quiz performance", weak_topics[0]["reason"])

        # 5. Log a study session
        session = self.tracker.track_study_session(student_id, "topic_1", 30, 0.9)
        self.assertIsNotNone(session["session_id"])
        self.assertEqual(session["duration_minutes"], 30)

        # 6. Pass quiz for topic_1 (score 90.0) -> should be unflagged (removed from weak)
        self.tracker.track_quiz_attempt(student_id, "topic_1", 90.0, 10)
        weak_topics = self.repo.get_weak_topics(student_id)
        self.assertEqual(len(weak_topics), 0, "Weak topic should be removed when quiz is passed")

    def test_analytics_computations(self):
        """Verify analytics values, time distributions, and completion rate math."""
        profile = self.profile_service.create_profile("Charlie", "charlie@example.com")
        student_id = profile.id
        
        # Log study progress
        # Completed topic_1 (30 mins study target)
        self.tracker.track_topic_progress(student_id, "topic_1", 0.7, True)
        # Incompleted topic_2 with 0.5 confidence
        self.tracker.track_topic_progress(student_id, "topic_2", 0.5, False)
        
        # Log sessions
        self.tracker.track_study_session(student_id, "topic_1", 20, 0.95)
        self.tracker.track_study_session(student_id, "topic_2", 40, 0.8)
        
        # Log quizzes
        self.tracker.track_quiz_attempt(student_id, "topic_1", 80.0, 5)
        self.tracker.track_quiz_attempt(student_id, "topic_1", 90.0, 5)
        
        report = self.analytics.get_analytics(student_id)
        
        # 1. Total topics = 2, completed = 1 -> completion rate = 50.0%
        self.assertEqual(report["completion_rate"], 50.0)
        
        # 2. Avg confidence = (0.7 + 0.5) / 2 = 0.6
        self.assertEqual(report["average_confidence"], 0.6)
        
        # 3. Total study time = 20 + 40 = 60 mins
        self.assertEqual(report["total_study_time_minutes"], 60)
        
        # 4. Average quiz score = (80 + 90) / 2 = 85.0%
        self.assertEqual(report["average_quiz_score"], 85.0)
        
        # 5. Study time by difficulty:
        # topic_1 (Beginner) = 20 mins
        # topic_2 (Intermediate) = 40 mins
        self.assertEqual(report["study_time_distribution_by_difficulty"]["Beginner"], 20)
        self.assertEqual(report["study_time_distribution_by_difficulty"]["Intermediate"], 40)
        
        # 6. Weak topic listing (topic_2 is weak because confidence is 0.5 < 0.6)
        self.assertEqual(len(report["weak_topics"]), 1)
        self.assertEqual(report["weak_topics"][0]["topic_id"], "topic_2")

if __name__ == "__main__":
    unittest.main()
