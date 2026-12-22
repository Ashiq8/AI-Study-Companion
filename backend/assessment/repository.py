import sqlite3
import os
import json
from typing import List, Dict, Any, Optional

class AssessmentRepository:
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
            CREATE TABLE IF NOT EXISTS assessment_attempts (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                book_id TEXT NOT NULL,
                topic_id TEXT,
                score REAL,
                status TEXT NOT NULL,
                created_at TEXT,
                updated_at TEXT,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY(book_id) REFERENCES books(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS assessment_questions (
                id TEXT PRIMARY KEY,
                attempt_id TEXT NOT NULL,
                question_text TEXT NOT NULL,
                question_type TEXT NOT NULL,
                choices TEXT,
                correct_answer TEXT NOT NULL,
                points INTEGER NOT NULL,
                FOREIGN KEY(attempt_id) REFERENCES assessment_attempts(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS assessment_answers (
                id TEXT PRIMARY KEY,
                attempt_id TEXT NOT NULL,
                question_id TEXT NOT NULL,
                student_answer TEXT NOT NULL,
                points_awarded REAL,
                feedback TEXT,
                FOREIGN KEY(attempt_id) REFERENCES assessment_attempts(id) ON DELETE CASCADE,
                FOREIGN KEY(question_id) REFERENCES assessment_questions(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS mastery_scores (
                student_id TEXT NOT NULL,
                topic_id TEXT NOT NULL,
                mastery_score REAL NOT NULL,
                updated_at TEXT,
                PRIMARY KEY(student_id, topic_id),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY(topic_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS adaptive_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                topic_id TEXT NOT NULL,
                confidence_before REAL,
                confidence_after REAL,
                score_obtained REAL,
                timestamp TEXT,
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
            # Table might fail if students/books tables are not initialized yet.
            # In live scenarios, Phase 1 & 3 are completed, so this runs fine.
            print(f"Warning: Assessment tables init failed/delayed: {oe}")
        finally:
            conn.close()

    def create_attempt(self, att_id: str, student_id: str, book_id: str, topic_id: Optional[str], status: str, created_at: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO assessment_attempts (id, student_id, book_id, topic_id, score, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (att_id, student_id, book_id, topic_id, None, status, created_at, created_at)
            )
            conn.commit()
        finally:
            conn.close()

    def save_question(self, q_id: str, att_id: str, text: str, q_type: str, choices: Optional[List[str]], correct: str, points: int):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            choices_str = json.dumps(choices) if choices else None
            cursor.execute(
                """
                INSERT INTO assessment_questions (id, attempt_id, question_text, question_type, choices, correct_answer, points)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (q_id, att_id, text, q_type, choices_str, correct, points)
            )
            conn.commit()
        finally:
            conn.close()

    def save_answer(self, ans_id: str, attempt_id: str, q_id: str, answer: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            # Upsert student answer
            cursor.execute(
                """
                INSERT INTO assessment_answers (id, attempt_id, question_id, student_answer, points_awarded, feedback)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(attempt_id, question_id) DO UPDATE SET
                    student_answer = excluded.student_answer;
                """,
                (ans_id, attempt_id, q_id, answer, None, None)
            )
            conn.commit()
        except sqlite3.OperationalError:
            # Table might not have primary key on conflict helper for SQLite version < 3.24
            # Manual delete + insert fallback
            cursor.execute("DELETE FROM assessment_answers WHERE attempt_id = ? AND question_id = ?;", (attempt_id, q_id))
            cursor.execute(
                """
                INSERT INTO assessment_answers (id, attempt_id, question_id, student_answer, points_awarded, feedback)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (ans_id, attempt_id, q_id, answer, None, None)
            )
            conn.commit()
        finally:
            conn.close()

    def update_attempt_score(self, att_id: str, score: float, status: str, updated_at: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE assessment_attempts SET score = ?, status = ?, updated_at = ? WHERE id = ?;",
                (score, status, updated_at, att_id)
            )
            conn.commit()
        finally:
            conn.close()

    def grade_answer(self, att_id: str, q_id: str, points: float, feedback: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE assessment_answers SET points_awarded = ?, feedback = ? WHERE attempt_id = ? AND question_id = ?;",
                (points, feedback, att_id, q_id)
            )
            conn.commit()
        finally:
            conn.close()

    def get_attempt(self, att_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM assessment_attempts WHERE id = ?;", (att_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_questions(self, att_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM assessment_questions WHERE attempt_id = ?;", (att_id,))
            rows = cursor.fetchall()
            result = []
            for r in rows:
                item = dict(r)
                item["choices"] = json.loads(item["choices"]) if item["choices"] else None
                result.append(item)
            return result
        finally:
            conn.close()

    def get_answers(self, att_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM assessment_answers WHERE attempt_id = ?;", (att_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_history(self, student_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            # Join with topic titles for visual mapping
            cursor.execute(
                """
                SELECT aa.id, COALESCE(lo.title, 'General Diagnostic') as topic_title, 
                       aa.score, aa.status, aa.created_at
                FROM assessment_attempts aa
                LEFT JOIN learning_objects lo ON aa.topic_id = lo.id
                WHERE aa.student_id = ?
                ORDER BY aa.created_at DESC;
                """,
                (student_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def save_mastery_score(self, s_id: str, t_id: str, score: float, updated_at: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO mastery_scores (student_id, topic_id, mastery_score, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(student_id, topic_id) DO UPDATE SET
                    mastery_score = excluded.mastery_score,
                    updated_at = excluded.updated_at;
                """,
                (s_id, t_id, score, updated_at)
            )
            conn.commit()
        except sqlite3.OperationalError:
            cursor.execute("DELETE FROM mastery_scores WHERE student_id = ? AND topic_id = ?;", (s_id, t_id))
            cursor.execute(
                """
                INSERT INTO mastery_scores (student_id, topic_id, mastery_score, updated_at)
                VALUES (?, ?, ?, ?);
                """,
                (s_id, t_id, score, updated_at)
            )
            conn.commit()
        finally:
            conn.close()

    def get_mastery_scores(self, s_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT ms.topic_id, lo.title as topic_title, ms.mastery_score, ms.updated_at
                FROM mastery_scores ms
                JOIN learning_objects lo ON ms.topic_id = lo.id
                WHERE ms.student_id = ?;
                """,
                (s_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def save_adaptive_history(self, s_id: str, t_id: str, conf_before: float, conf_after: float, score: float, date: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO adaptive_history (student_id, topic_id, confidence_before, confidence_after, score_obtained, timestamp)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (s_id, t_id, conf_before, conf_after, score, date)
            )
            conn.commit()
        finally:
            conn.close()
