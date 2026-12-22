import unittest
import os
import sys
import sqlite3
import datetime

# Reconfigure stdout to UTF-8
sys.stdout.reconfigure(encoding='utf-8')

from student.repository import StudentRepository
from mentor.repository import MentorRepository
from mentor.context_builder import MentorContextBuilder
from mentor.prompt_builder import MentorPromptBuilder
from mentor.conversation_memory import ConversationMemory
from mentor.response_formatter import MentorResponseFormatter
from mentor.hint_engine import HintEngine

class MockLLMService:
    def __init__(self, response_text: str):
        self.response_text = response_text

    def generate(self, prompt: str) -> str:
        return self.response_text

class TestMentorEngine(unittest.TestCase):
    db_path = "test_mentor.db"

    def setUp(self):
        # Clean up database files
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception:
            pass
            
        # Instantiate repositories
        self.student_repo = StudentRepository(self.db_path)
        self.mentor_repo = MentorRepository(self.db_path)
        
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
            CREATE TABLE IF NOT EXISTS lo_objectives (
                lo_id TEXT,
                objective TEXT
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS lo_common_mistakes (
                lo_id TEXT,
                mistake TEXT
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS learning_roadmaps (
                id TEXT PRIMARY KEY,
                student_id TEXT,
                target_goal_id TEXT,
                status TEXT,
                version INTEGER,
                created_at TEXT
            );
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS roadmap_items (
                id TEXT PRIMARY KEY,
                roadmap_id TEXT,
                topic_id TEXT,
                sequence_number INTEGER,
                target_date TEXT,
                status TEXT,
                estimated_minutes INTEGER,
                recommended_style TEXT,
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
                updated_at TEXT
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
        
        self.context_builder = MentorContextBuilder(self.db_path)
        self.prompt_builder = MentorPromptBuilder()
        self.memory = ConversationMemory()
        self.formatter = MentorResponseFormatter()
        self.hint_engine = HintEngine(self.mentor_repo, MockLLMService('{"hint_1": "Level 1 mock", "hint_2": "Level 2 mock", "hint_3": "Level 3 mock"}'))

    def tearDown(self):
        try:
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
        except Exception:
            pass

    def test_mentor_context_builder(self):
        """Verify context aggregates student preferences and current topic details."""
        context = self.context_builder.build_context("student_1", "topic_1")
        self.assertEqual(context["student_name"], "Alice")
        self.assertEqual(context["preferred_style"], "Hands-on")
        self.assertEqual(context["current_topic"]["title"], "Matrices")
        self.assertEqual(context["current_topic"]["teaching_analogy"], "Think of a grid")
        
        prompt_str = self.context_builder.format_context_for_prompt(context)
        self.assertIn("Alice", prompt_str)
        self.assertIn("Matrices", prompt_str)

    def test_mentor_prompt_builder_styles(self):
        """Verify system prompt tailors instructions to learning formats."""
        hands_on_prompt = self.prompt_builder.build_system_prompt("Hands-on")
        self.assertIn("practical coding", hands_on_prompt.lower())
        
        mcq_prompt = self.prompt_builder.build_system_prompt("MCQ")
        self.assertIn("multiple-choice question", mcq_prompt.lower())

    def test_mentor_response_formatter_fallbacks(self):
        """Verify response formatter parses LLM JSON outputs and provides safe fallbacks."""
        # Valid JSON
        valid_json = '{"explanation": "This is math.", "analogy": "Analogy text.", "example": "Example text.", "practice_question": "Solve this?", "suggested_next_step": "Learn vectors."}'
        res = self.formatter.format_response(valid_json)
        self.assertEqual(res.explanation, "This is math.")
        self.assertEqual(res.analogy, "Analogy text.")

        # Invalid JSON fallback
        invalid_text = "This is a plain text explanation that does not parse as JSON."
        res_fallback = self.formatter.format_response(invalid_text)
        self.assertEqual(res_fallback.explanation, invalid_text)
        self.assertIn("textbook concept analogies", res_fallback.analogy)

    def test_progressive_hints_state(self):
        """Verify hint engine serves hints sequentially and caps at final solution."""
        student_id = "student_1"
        q_id = "q_1"
        
        # Serve Level 1
        h1 = self.hint_engine.get_next_hint(student_id, q_id, "What is 2+2?", "4")
        self.assertEqual(h1["hint_level"], 1)
        self.assertEqual(h1["hint_text"], "Level 1 mock")
        self.assertFalse(h1["is_final_solution"])

        # Serve Level 2
        h2 = self.hint_engine.get_next_hint(student_id, q_id, "What is 2+2?", "4")
        self.assertEqual(h2["hint_level"], 2)
        self.assertEqual(h2["hint_text"], "Level 2 mock")
        self.assertFalse(h2["is_final_solution"])

        # Serve Level 3
        h3 = self.hint_engine.get_next_hint(student_id, q_id, "What is 2+2?", "4")
        self.assertEqual(h3["hint_level"], 3)
        self.assertEqual(h3["hint_text"], "Level 3 mock")
        self.assertFalse(h3["is_final_solution"])

        # Serve Level 4 (solution)
        h4 = self.hint_engine.get_next_hint(student_id, q_id, "What is 2+2?", "4")
        self.assertEqual(h4["hint_level"], 4)
        self.assertIn("correct answer is '4'", h4["hint_text"])
        self.assertTrue(h4["is_final_solution"])

    def test_conversation_memory(self):
        """Verify chat turn memory logs are fetched and formatted for roles."""
        sess_id = "ms_test_1"
        now = datetime.datetime.utcnow().isoformat()
        
        # Insert session first to satisfy foreign key
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO mentor_sessions (id, student_id, current_topic_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?);",
            (sess_id, "student_1", None, now, now)
        )
        conn.commit()
        conn.close()
        
        self.mentor_repo.save_message(sess_id, "Student", "Hello", now)
        self.mentor_repo.save_message(sess_id, "Mentor", "Hi there!", now)

        history = self.memory.get_history_as_messages(self.mentor_repo, sess_id)
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["role"], "user")
        self.assertEqual(history[0]["content"], "Hello")
        self.assertEqual(history[1]["role"], "assistant")
        self.assertEqual(history[1]["content"], "Hi there!")

if __name__ == "__main__":
    unittest.main()
