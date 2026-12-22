import sqlite3
import os
from typing import List, Dict, Any, Optional

class RoadmapRepository:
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
            CREATE TABLE IF NOT EXISTS learning_roadmaps (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                target_goal_id TEXT,
                status TEXT NOT NULL, -- Active, Superseded
                version INTEGER NOT NULL,
                created_at TEXT,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS roadmap_items (
                id TEXT PRIMARY KEY,
                roadmap_id TEXT NOT NULL,
                topic_id TEXT NOT NULL,
                sequence_number INTEGER NOT NULL,
                target_date TEXT NOT NULL,
                status TEXT NOT NULL, -- Locked, Unlocked, Completed
                estimated_minutes INTEGER NOT NULL,
                recommended_style TEXT NOT NULL,
                reason TEXT NOT NULL,
                FOREIGN KEY(roadmap_id) REFERENCES learning_roadmaps(id) ON DELETE CASCADE,
                FOREIGN KEY(topic_id) REFERENCES learning_objects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS roadmap_progress (
                student_id TEXT NOT NULL,
                roadmap_item_id TEXT PRIMARY KEY,
                actual_minutes_spent INTEGER NOT NULL,
                completion_date TEXT,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY(roadmap_item_id) REFERENCES roadmap_items(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS roadmap_versions (
                roadmap_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                change_log TEXT,
                created_at TEXT,
                PRIMARY KEY(roadmap_id, version),
                FOREIGN KEY(roadmap_id) REFERENCES learning_roadmaps(id) ON DELETE CASCADE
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
            print(f"Warning: Roadmap tables init failed/delayed: {oe}")
        finally:
            conn.close()

    def create_roadmap(self, r_id: str, s_id: str, goal_id: Optional[str], version: int, created_at: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO learning_roadmaps (id, student_id, target_goal_id, status, version, created_at)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (r_id, s_id, goal_id, "Active", version, created_at)
            )
            conn.commit()
        finally:
            conn.close()

    def supersede_roadmaps(self, s_id: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE learning_roadmaps SET status = 'Superseded' WHERE student_id = ? AND status = 'Active';",
                (s_id,)
            )
            conn.commit()
        finally:
            conn.close()

    def save_roadmap_item(self, item_id: str, r_id: str, t_id: str, seq: int, date: str, status: str, mins: int, style: str, reason: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO roadmap_items (id, roadmap_id, topic_id, sequence_number, target_date, status, estimated_minutes, recommended_style, reason)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (item_id, r_id, t_id, seq, date, status, mins, style, reason)
            )
            conn.commit()
        finally:
            conn.close()

    def get_active_roadmap(self, s_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM learning_roadmaps WHERE student_id = ? AND status = 'Active';",
                (s_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_roadmap_items(self, r_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT ri.*, lo.title as topic_title
                FROM roadmap_items ri
                JOIN learning_objects lo ON ri.topic_id = lo.id
                WHERE ri.roadmap_id = ?
                ORDER BY ri.sequence_number ASC;
                """,
                (r_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def update_item_status(self, item_id: str, status: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE roadmap_items SET status = ? WHERE id = ?;",
                (status, item_id)
            )
            conn.commit()
        finally:
            conn.close()

    def update_item_date(self, item_id: str, date: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE roadmap_items SET target_date = ? WHERE id = ?;",
                (date, item_id)
            )
            conn.commit()
        finally:
            conn.close()

    def save_progress(self, s_id: str, roadmap_item_id: str, minutes: int, date: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO roadmap_progress (student_id, roadmap_item_id, actual_minutes_spent, completion_date)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(roadmap_item_id) DO UPDATE SET
                    actual_minutes_spent = excluded.actual_minutes_spent,
                    completion_date = excluded.completion_date;
                """,
                (s_id, roadmap_item_id, minutes, date)
            )
            conn.commit()
        except sqlite3.OperationalError:
            cursor.execute("DELETE FROM roadmap_progress WHERE roadmap_item_id = ?;", (roadmap_item_id,))
            cursor.execute(
                """
                INSERT INTO roadmap_progress (student_id, roadmap_item_id, actual_minutes_spent, completion_date)
                VALUES (?, ?, ?, ?);
                """,
                (s_id, roadmap_item_id, minutes, date)
            )
            conn.commit()
        finally:
            conn.close()

    def get_progress(self, roadmap_item_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM roadmap_progress WHERE roadmap_item_id = ?;", (roadmap_item_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def save_version(self, r_id: str, version: int, log: str, date: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO roadmap_versions (roadmap_id, version, change_log, created_at) VALUES (?, ?, ?, ?);",
                (r_id, version, log, date)
            )
            conn.commit()
        finally:
            conn.close()

    def get_max_version(self, s_id: str) -> int:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COALESCE(MAX(version), 0) as max_v FROM learning_roadmaps WHERE student_id = ?;",
                (s_id,)
            )
            return cursor.fetchone()["max_v"] or 0
        finally:
            conn.close()
