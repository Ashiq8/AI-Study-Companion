import sqlite3
import os
from typing import List, Dict, Any, Optional

class InterviewRepository:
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
            CREATE TABLE IF NOT EXISTS interview_sessions (
                session_id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                interview_type TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                overall_score REAL,
                status TEXT NOT NULL, -- Active, Completed
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS interview_questions (
                question_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                topic_id TEXT,
                question_text TEXT NOT NULL,
                question_type TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                expected_answer TEXT,
                rubric TEXT,
                FOREIGN KEY(session_id) REFERENCES interview_sessions(session_id) ON DELETE CASCADE,
                FOREIGN KEY(topic_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS interview_answers (
                answer_id TEXT PRIMARY KEY,
                question_id TEXT NOT NULL,
                student_answer TEXT NOT NULL,
                llm_feedback TEXT,
                score REAL,
                answered_at TEXT,
                FOREIGN KEY(question_id) REFERENCES interview_questions(question_id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS interview_feedback (
                feedback_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                strengths TEXT,
                weaknesses TEXT,
                recommended_topics TEXT,
                mentor_comments TEXT,
                FOREIGN KEY(session_id) REFERENCES interview_sessions(session_id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS interview_scores (
                student_id TEXT PRIMARY KEY,
                average_score REAL,
                communication_score REAL,
                technical_score REAL,
                problem_solving_score REAL,
                confidence_score REAL,
                last_updated TEXT,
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
        except sqlite3.OperationalError as oe:
            print(f"Warning: Interview tables init failed/delayed: {oe}")
        finally:
            conn.close()

    def create_session(self, session_id: str, student_id: str, interview_type: str, difficulty: str, started_at: str) -> Dict[str, Any]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO interview_sessions (session_id, student_id, interview_type, difficulty, started_at, status)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (session_id, student_id, interview_type, difficulty, started_at, "Active")
            )
            conn.commit()
            return {
                "session_id": session_id,
                "student_id": student_id,
                "interview_type": interview_type,
                "difficulty": difficulty,
                "started_at": started_at,
                "status": "Active"
            }
        finally:
            conn.close()

    def update_session(self, session_id: str, difficulty: str, ended_at: Optional[str] = None, overall_score: Optional[float] = None, status: str = "Active"):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE interview_sessions
                SET difficulty = ?, ended_at = ?, overall_score = ?, status = ?
                WHERE session_id = ?;
                """,
                (difficulty, ended_at, overall_score, status, session_id)
            )
            conn.commit()
        finally:
            conn.close()

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM interview_sessions WHERE session_id = ?;", (session_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def save_question(self, question_id: str, session_id: str, topic_id: Optional[str], question_text: str, question_type: str, difficulty: str, expected_answer: Optional[str], rubric: Optional[str]):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO interview_questions (question_id, session_id, topic_id, question_text, question_type, difficulty, expected_answer, rubric)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (question_id, session_id, topic_id, question_text, question_type, difficulty, expected_answer, rubric)
            )
            conn.commit()
        finally:
            conn.close()

    def get_question(self, question_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM interview_questions WHERE question_id = ?;", (question_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_questions_by_session(self, session_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM interview_questions WHERE session_id = ?;", (session_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def save_answer(self, answer_id: str, question_id: str, student_answer: str, llm_feedback: str, score: float, answered_at: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO interview_answers (answer_id, question_id, student_answer, llm_feedback, score, answered_at)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (answer_id, question_id, student_answer, llm_feedback, score, answered_at)
            )
            conn.commit()
        finally:
            conn.close()

    def get_answers_by_session(self, session_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT ia.*, iq.topic_id, iq.question_text, iq.difficulty
                FROM interview_answers ia
                JOIN interview_questions iq ON ia.question_id = iq.question_id
                WHERE iq.session_id = ?;
                """,
                (session_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def save_feedback(self, feedback_id: str, session_id: str, strengths: str, weaknesses: str, recommended_topics: str, mentor_comments: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO interview_feedback (feedback_id, session_id, strengths, weaknesses, recommended_topics, mentor_comments)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(feedback_id) DO UPDATE SET
                    strengths = excluded.strengths,
                    weaknesses = excluded.weaknesses,
                    recommended_topics = excluded.recommended_topics,
                    mentor_comments = excluded.mentor_comments;
                """,
                (feedback_id, session_id, strengths, weaknesses, recommended_topics, mentor_comments)
            )
            conn.commit()
        except sqlite3.OperationalError:
            cursor.execute("DELETE FROM interview_feedback WHERE session_id = ?;", (session_id,))
            cursor.execute(
                """
                INSERT INTO interview_feedback (feedback_id, session_id, strengths, weaknesses, recommended_topics, mentor_comments)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (feedback_id, session_id, strengths, weaknesses, recommended_topics, mentor_comments)
            )
            conn.commit()
        finally:
            conn.close()

    def get_feedback(self, session_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM interview_feedback WHERE session_id = ?;", (session_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def save_student_scores(self, student_id: str, average: float, comm: float, tech: float, pb_solv: float, conf: float, last_updated: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO interview_scores (student_id, average_score, communication_score, technical_score, problem_solving_score, confidence_score, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id) DO UPDATE SET
                    average_score = excluded.average_score,
                    communication_score = excluded.communication_score,
                    technical_score = excluded.technical_score,
                    problem_solving_score = excluded.problem_solving_score,
                    confidence_score = excluded.confidence_score,
                    last_updated = excluded.last_updated;
                """,
                (student_id, average, comm, tech, pb_solv, conf, last_updated)
            )
            conn.commit()
        except sqlite3.OperationalError:
            cursor.execute("DELETE FROM interview_scores WHERE student_id = ?;", (student_id,))
            cursor.execute(
                """
                INSERT INTO interview_scores (student_id, average_score, communication_score, technical_score, problem_solving_score, confidence_score, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (student_id, average, comm, tech, pb_solv, conf, last_updated)
            )
            conn.commit()
        finally:
            conn.close()

    def get_student_scores(self, student_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM interview_scores WHERE student_id = ?;", (student_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_sessions_by_student(self, student_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM interview_sessions WHERE student_id = ? ORDER BY started_at DESC;", (student_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
