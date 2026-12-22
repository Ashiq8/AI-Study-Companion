import sqlite3
import os
from typing import List, Dict, Any, Optional

class StudentRepository:
    def __init__(self, db_path: str = "curriculum.db"):
        self.db_path = db_path
        self._initialize_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _initialize_db(self):
        statements = [
            """
            CREATE TABLE IF NOT EXISTS students (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                preferred_learning_style TEXT,
                daily_study_hours REAL,
                created_at TEXT,
                updated_at TEXT
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS student_goals (
                id TEXT PRIMARY KEY,
                student_id TEXT,
                goal_text TEXT NOT NULL,
                target_date TEXT,
                status TEXT,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS student_topic_progress (
                student_id TEXT,
                topic_id TEXT,
                confidence_score REAL,
                completed_at TEXT,
                is_completed INTEGER,
                PRIMARY KEY(student_id, topic_id),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS student_weak_topics (
                student_id TEXT,
                topic_id TEXT,
                confidence_score REAL,
                reason TEXT,
                PRIMARY KEY(student_id, topic_id),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS student_study_sessions (
                id TEXT PRIMARY KEY,
                student_id TEXT,
                topic_id TEXT,
                duration_minutes INTEGER,
                focus_score REAL,
                session_date TEXT,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS student_quiz_history (
                id TEXT PRIMARY KEY,
                student_id TEXT,
                topic_id TEXT,
                score REAL,
                total_questions INTEGER,
                attempt_date TEXT,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """
        ]
        
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            for stmt in statements:
                cursor.execute(stmt)
            conn.commit()
        finally:
            conn.close()

    def create_student(self, s_id: str, name: str, email: str, style: str, hours: float, created_at: str) -> Dict[str, Any]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO students (id, name, email, preferred_learning_style, daily_study_hours, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (s_id, name, email, style, hours, created_at, created_at)
            )
            conn.commit()
            return {"id": s_id, "name": name, "email": email, "preferred_learning_style": style, "daily_study_hours": hours}
        finally:
            conn.close()

    def get_student(self, s_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM students WHERE id = ?;", (s_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_student(self, s_id: str, name: str, email: str, updated_at: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE students SET name = ?, email = ?, updated_at = ? WHERE id = ?;",
                (name, email, updated_at, s_id)
            )
            conn.commit()
        finally:
            conn.close()

    def update_preferences(self, s_id: str, style: str, hours: float, updated_at: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE students SET preferred_learning_style = ?, daily_study_hours = ?, updated_at = ? WHERE id = ?;",
                (style, hours, updated_at, s_id)
            )
            conn.commit()
        finally:
            conn.close()

    def add_goal(self, g_id: str, s_id: str, text: str, target_date: str, status: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO student_goals (id, student_id, goal_text, target_date, status) VALUES (?, ?, ?, ?, ?);",
                (g_id, s_id, text, target_date, status)
            )
            conn.commit()
        finally:
            conn.close()

    def get_goals(self, s_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM student_goals WHERE student_id = ?;", (s_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def save_topic_progress(self, s_id: str, t_id: str, confidence: float, is_completed: bool, completed_at: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO student_topic_progress (student_id, topic_id, confidence_score, completed_at, is_completed)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(student_id, topic_id) DO UPDATE SET
                    confidence_score = excluded.confidence_score,
                    completed_at = excluded.completed_at,
                    is_completed = excluded.is_completed;
                """,
                (s_id, t_id, confidence, completed_at, 1 if is_completed else 0)
            )
            conn.commit()
        finally:
            conn.close()

    def get_topic_progress(self, s_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM student_topic_progress WHERE student_id = ?;", (s_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def save_weak_topic(self, s_id: str, t_id: str, confidence: float, reason: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO student_weak_topics (student_id, topic_id, confidence_score, reason)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(student_id, topic_id) DO UPDATE SET
                    confidence_score = excluded.confidence_score,
                    reason = excluded.reason;
                """,
                (s_id, t_id, confidence, reason)
            )
            conn.commit()
        finally:
            conn.close()

    def remove_weak_topic(self, s_id: str, t_id: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM student_weak_topics WHERE student_id = ? AND topic_id = ?;", (s_id, t_id))
            conn.commit()
        finally:
            conn.close()

    def get_weak_topics(self, s_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM student_weak_topics WHERE student_id = ?;", (s_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def save_study_session(self, ses_id: str, s_id: str, t_id: str, duration: int, focus: float, date: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO student_study_sessions (id, student_id, topic_id, duration_minutes, focus_score, session_date)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (ses_id, s_id, t_id, duration, focus, date)
            )
            conn.commit()
        finally:
            conn.close()

    def get_study_sessions(self, s_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM student_study_sessions WHERE student_id = ?;", (s_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def save_quiz_attempt(self, att_id: str, s_id: str, t_id: str, score: float, total_questions: int, date: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO student_quiz_history (id, student_id, topic_id, score, total_questions, attempt_date)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (att_id, s_id, t_id, score, total_questions, date)
            )
            conn.commit()
        finally:
            conn.close()

    def get_quiz_history(self, s_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM student_quiz_history WHERE student_id = ?;", (s_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
