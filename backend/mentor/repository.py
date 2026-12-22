import sqlite3
import os
import uuid
from typing import List, Dict, Any, Optional

class MentorRepository:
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
            CREATE TABLE IF NOT EXISTS mentor_sessions (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                current_topic_id TEXT,
                created_at TEXT,
                updated_at TEXT,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY(current_topic_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS mentor_messages (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                sender TEXT NOT NULL, -- Student, Mentor
                message_text TEXT NOT NULL,
                timestamp TEXT,
                FOREIGN KEY(session_id) REFERENCES mentor_sessions(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS mentor_hints (
                question_id TEXT NOT NULL,
                hint_level INTEGER NOT NULL,
                hint_text TEXT NOT NULL,
                PRIMARY KEY(question_id, hint_level)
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
            print(f"Warning: Mentor tables init failed/delayed: {oe}")
        finally:
            conn.close()

    def create_or_get_session(self, student_id: str, topic_id: Optional[str], created_at: str) -> Dict[str, Any]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            # Try to fetch last active session for this student and topic
            if topic_id:
                cursor.execute(
                    """
                    SELECT * FROM mentor_sessions 
                    WHERE student_id = ? AND current_topic_id = ? 
                    ORDER BY updated_at DESC LIMIT 1;
                    """,
                    (student_id, topic_id)
                )
            else:
                cursor.execute(
                    """
                    SELECT * FROM mentor_sessions 
                    WHERE student_id = ? 
                    ORDER BY updated_at DESC LIMIT 1;
                    """,
                    (student_id,)
                )
                
            row = cursor.fetchone()
            if row:
                # Update updated_at
                cursor.execute(
                    "UPDATE mentor_sessions SET updated_at = ? WHERE id = ?;",
                    (created_at, row["id"])
                )
                conn.commit()
                return dict(row)
                
            # Else create a new session
            s_id = f"ms_{uuid.uuid4().hex[:8]}"
            cursor.execute(
                """
                INSERT INTO mentor_sessions (id, student_id, current_topic_id, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?);
                """,
                (s_id, student_id, topic_id, created_at, created_at)
            )
            conn.commit()
            return {"id": s_id, "student_id": student_id, "current_topic_id": topic_id, "created_at": created_at, "updated_at": created_at}
        finally:
            conn.close()

    def save_message(self, session_id: str, sender: str, text: str, timestamp: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            m_id = f"msg_{uuid.uuid4().hex[:8]}"
            cursor.execute(
                """
                INSERT INTO mentor_messages (id, session_id, sender, message_text, timestamp)
                VALUES (?, ?, ?, ?, ?);
                """,
                (m_id, session_id, sender, text, timestamp)
            )
            cursor.execute("UPDATE mentor_sessions SET updated_at = ? WHERE id = ?;", (timestamp, session_id))
            conn.commit()
        finally:
            conn.close()

    def get_messages(self, session_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT sender, message_text, timestamp 
                FROM mentor_messages 
                WHERE session_id = ? 
                ORDER BY timestamp ASC LIMIT ?;
                """,
                (session_id, limit)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_active_session(self, student_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM mentor_sessions WHERE student_id = ? ORDER BY updated_at DESC LIMIT 1;",
                (student_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def save_hint(self, question_id: str, level: int, text: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO mentor_hints (question_id, hint_level, hint_text)
                VALUES (?, ?, ?)
                ON CONFLICT(question_id, hint_level) DO UPDATE SET
                    hint_text = excluded.hint_text;
                """,
                (question_id, level, text)
            )
            conn.commit()
        except sqlite3.OperationalError:
            cursor.execute("DELETE FROM mentor_hints WHERE question_id = ? AND hint_level = ?;", (question_id, level))
            cursor.execute(
                "INSERT INTO mentor_hints (question_id, hint_level, hint_text) VALUES (?, ?, ?);",
                (question_id, level, text)
            )
            conn.commit()
        finally:
            conn.close()

    def get_hint(self, question_id: str, level: int) -> Optional[str]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT hint_text FROM mentor_hints WHERE question_id = ? AND hint_level = ?;",
                (question_id, level)
            )
            row = cursor.fetchone()
            return row["hint_text"] if row else None
        finally:
            conn.close()

    def get_all_hints(self, question_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT hint_level, hint_text FROM mentor_hints WHERE question_id = ? ORDER BY hint_level ASC;",
                (question_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()
