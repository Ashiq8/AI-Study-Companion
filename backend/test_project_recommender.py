import unittest
import os
import sqlite3
import datetime

from student.repository import StudentRepository
from project_recommender.repository import ProjectRecommenderRepository
from project_recommender.skill_analyzer import SkillAnalyzer
from project_recommender.prerequisite_checker import PrerequisiteChecker
from project_recommender.difficulty_estimator import ProjectDifficultyEstimator
from project_recommender.project_matcher import ProjectMatcher
from project_recommender.dataset_recommender import DatasetRecommender
from project_recommender.github_recommender import GithubRecommender
from project_recommender.analytics import ProjectAnalytics

class TestProjectRecommenderEngine(unittest.TestCase):
    db_path = "test_recommender.db"

    def setUp(self):
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception:
            pass

        self.student_repo = StudentRepository(self.db_path)
        self.project_repo = ProjectRecommenderRepository(self.db_path)

        # Build mock learning_objects schema to enable foreign keys or general content checks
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
            CREATE TABLE IF NOT EXISTS student_topic_progress (
                student_id TEXT,
                topic_id TEXT,
                confidence_score REAL,
                completed_at TEXT,
                is_completed INTEGER,
                PRIMARY KEY(student_id, topic_id)
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS mastery_scores (
                student_id TEXT NOT NULL,
                topic_id TEXT NOT NULL,
                mastery_score REAL NOT NULL,
                last_evaluated TEXT,
                PRIMARY KEY (student_id, topic_id)
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS interview_scores (
                student_id TEXT PRIMARY KEY,
                average_score REAL,
                communication_score REAL,
                technical_score REAL,
                problem_solving_score REAL,
                confidence_score REAL,
                last_updated TEXT
            );
            """
        )
        
        # Insert mock lo
        cursor.execute(
            """
            INSERT INTO learning_objects (id, title, difficulty, estimated_minutes, concept, skill)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            ("topic_m1", "Matrices", "Beginner", 30, "Matrices addition", "SQL, Pandas")
        )
        conn.commit()
        conn.close()

        # Create student profile
        self.student_repo.create_student("student_1", "Bob", "bob@example.com", "Hands-on", 2.0, "2026-07-24T10:00:00")
        self.student_repo.add_goal("goal_1", "student_1", "I want to become an AI Engineer", "2026-12-31", "Active")

        # Mark topic_m1 as completed so skill analysis picks it up
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO student_topic_progress (student_id, topic_id, confidence_score, completed_at, is_completed) VALUES (?, ?, ?, ?, ?);", ("student_1", "topic_m1", 0.9, "2026-07-24", 1))
        conn.commit()
        conn.close()

        self.skill_analyzer = SkillAnalyzer(self.db_path)
        self.prereq_checker = PrerequisiteChecker(self.db_path)
        self.diff_estimator = ProjectDifficultyEstimator(self.db_path)
        self.matcher = ProjectMatcher(self.project_repo)
        self.dataset_rec = DatasetRecommender(self.project_repo)
        self.github_rec = GithubRecommender(self.project_repo)
        self.analytics = ProjectAnalytics(self.project_repo)

    def tearDown(self):
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception:
            pass

    def test_skill_analysis_and_prerequisites(self):
        """Verify completed topics and high masteries maps to correct programming skills."""
        # Check starting state (none completed, falls back to default SQL, Pandas)
        skills = self.skill_analyzer.analyze_student_skills("student_1")
        self.assertIn("SQL", skills)

        # Check prerequisite checker on target: should be ready because "Matrices" is completed
        is_ready, missing = self.prereq_checker.check_prerequisites("student_1", "Matrices")
        self.assertTrue(is_ready)
        self.assertEqual(len(missing), 0)

        # Check prerequisite failure
        is_ready2, missing2 = self.prereq_checker.check_prerequisites("student_1", "Missing Concept ABC")
        self.assertFalse(is_ready2)
        self.assertIn("Missing Concept ABC", missing2)

    def test_difficulty_estimation(self):
        """Verify difficulty updates based on student masteries and interview averages."""
        # Base state should be Beginner since scores are 0.0
        lvl = self.diff_estimator.estimate_student_level("student_1")
        self.assertEqual(lvl, "Beginner")

        # Mock high interview score
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO interview_scores (student_id, average_score, last_updated) VALUES (?, ?, ?);",
            ("student_1", 9.0, "2026-07-24")
        )
        conn.commit()
        conn.close()

        # Should promote to Expert
        lvl2 = self.diff_estimator.estimate_student_level("student_1")
        self.assertEqual(lvl2, "Expert")

    def test_project_ranking_algorithm(self):
        """Verify matcher scores projects and outputs appropriate confidence rankings."""
        recs = self.matcher.get_ranked_recommendations("student_1")
        self.assertEqual(len(recs), 5)
        # Verify first matches "AI Engineer" since student goals target AI Engineer!
        self.assertEqual(recs[0]["career_category"], "AI Engineer")

    def test_dataset_and_github_recommendations(self):
        """Verify templates and datasets retrieve correct attributes."""
        ds = self.dataset_rec.get_dataset_for_project("proj_tumor_seg")
        self.assertIsNotNone(ds)
        self.assertEqual(ds["dataset_name"], "Brain MRI")

        gt = self.github_rec.get_template_for_project("proj_enterprise_tutor")
        self.assertIsNotNone(gt)
        self.assertIn("LangChain", gt["readme_template"])

    def test_persistence_and_analytics(self):
        """Verify project completion records properly and updates analytics dashboard parameters."""
        self.project_repo.save_completed_project("student_1", "proj_sales_db", "https://github.com/test", 8.5)
        
        history = self.project_repo.get_completed_projects("student_1")
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["project_id"], "proj_sales_db")
        self.assertEqual(history[0]["student_score"], 8.5)

        stats = self.analytics.get_statistics("student_1")
        self.assertEqual(stats["projects_completed"], 1)
        self.assertEqual(stats["average_difficulty"], "Beginner")
        self.assertGreater(stats["portfolio_score"], 0.0)

if __name__ == "__main__":
    unittest.main()
