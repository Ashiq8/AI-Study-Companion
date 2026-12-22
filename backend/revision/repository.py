import sqlite3
import os
import uuid
from typing import List, Dict, Any, Optional

class RevisionRepository:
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
            CREATE TABLE IF NOT EXISTS revision_schedule (
                student_id TEXT NOT NULL,
                topic_id TEXT NOT NULL,
                ease_factor REAL NOT NULL,
                interval INTEGER NOT NULL,
                repetitions INTEGER NOT NULL,
                last_review_date TEXT,
                next_review_date TEXT NOT NULL,
                PRIMARY KEY(student_id, topic_id),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY(topic_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS revision_history (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                topic_id TEXT NOT NULL,
                review_date TEXT NOT NULL,
                quality_score INTEGER NOT NULL,
                difficulty_adapted TEXT NOT NULL,
                actual_minutes_spent INTEGER NOT NULL,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY(topic_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS review_attempts (
                history_id TEXT PRIMARY KEY,
                question_text TEXT,
                student_answer TEXT,
                is_correct INTEGER,
                FOREIGN KEY(history_id) REFERENCES revision_history(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS memory_scores (
                student_id TEXT NOT NULL,
                topic_id TEXT NOT NULL,
                retention_index REAL NOT NULL,
                last_calculated TEXT NOT NULL,
                PRIMARY KEY(student_id, topic_id),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY(topic_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """
        ]
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            for stmt in statements:
                cursor.execute(stmt)
            conn.commit()
        except sqlite3.OperationalError as oe:
            print(f"Warning: Revision tables init failed/delayed: {oe}")
        finally:
            conn.close()

    def create_or_update_schedule(self, student_id: str, topic_id: str, ef: float, interval: int, reps: int, last_date: Optional[str], next_date: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO revision_schedule (student_id, topic_id, ease_factor, interval, repetitions, last_review_date, next_review_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id, topic_id) DO UPDATE SET
                    ease_factor = excluded.ease_factor,
                    interval = excluded.interval,
                    repetitions = excluded.repetitions,
                    last_review_date = excluded.last_review_date,
                    next_review_date = excluded.next_review_date;
                """,
                (student_id, topic_id, ef, interval, reps, last_date, next_date)
            )
            conn.commit()
        finally:
            conn.close()

    def get_schedule(self, student_id: str, topic_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM revision_schedule WHERE student_id = ? AND topic_id = ?;",
                (student_id, topic_id)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_due_schedules(self, student_id: str, date_str: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT rs.*, lo.title as topic_title
                FROM revision_schedule rs
                JOIN learning_objects lo ON rs.topic_id = lo.id
                WHERE rs.student_id = ? AND rs.next_review_date <= ?
                ORDER BY rs.next_review_date ASC;
                """,
                (student_id, date_str)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_upcoming_schedules(self, student_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT rs.*, lo.title as topic_title
                FROM revision_schedule rs
                JOIN learning_objects lo ON rs.topic_id = lo.id
                WHERE rs.student_id = ?
                ORDER BY rs.next_review_date ASC;
                """,
                (student_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def save_history(self, student_id: str, topic_id: str, date_str: str, quality: int, adapted: str, mins: int) -> str:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            h_id = f"rh_{uuid.uuid4().hex[:8]}"
            cursor.execute(
                """
                INSERT INTO revision_history (id, student_id, topic_id, review_date, quality_score, difficulty_adapted, actual_minutes_spent)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (h_id, student_id, topic_id, date_str, quality, adapted, mins)
            )
            conn.commit()
            return h_id
        finally:
            conn.close()

    def save_attempt(self, history_id: str, q_text: str, answer: Optional[str], correct: Optional[bool]):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            is_corr = 1 if correct else (0 if correct is not None else None)
            cursor.execute(
                """
                INSERT INTO review_attempts (history_id, question_text, student_answer, is_correct)
                VALUES (?, ?, ?, ?);
                """,
                (history_id, q_text, answer, is_corr)
            )
            conn.commit()
        finally:
            conn.close()

    def save_memory_score(self, student_id: str, topic_id: str, retention: float, calculated_at: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO memory_scores (student_id, topic_id, retention_index, last_calculated)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(student_id, topic_id) DO UPDATE SET
                    retention_index = excluded.retention_index,
                    last_calculated = excluded.last_calculated;
                """,
                (student_id, topic_id, retention, calculated_at)
            )
            conn.commit()
        finally:
            conn.close()

    def get_history(self, student_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT rh.*, lo.title as topic_title
                FROM revision_history rh
                JOIN learning_objects lo ON rh.topic_id = lo.id
                WHERE rh.student_id = ?
                ORDER BY rh.review_date DESC;
                """,
                (student_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
