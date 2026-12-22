import sqlite3
import os
from typing import List, Dict, Any, Optional

class KnowledgeGraphRepository:
    def __init__(self, db_path: str = "curriculum.db"):
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(f"Database file not found: {self.db_path}")
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_all_topics(self) -> List[Dict[str, Any]]:
        """Retrieves all topics/learning objects metadata from SQLite."""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, title, difficulty, cognitive_load, estimated_minutes, 
                       start_page, end_page, concept, skill 
                FROM learning_objects;
                """
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_all_prerequisites(self) -> List[Dict[str, Any]]:
        """Retrieves all topic-to-topic prerequisite title mappings."""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT lo_id, prerequisite_topic_title FROM lo_prerequisites;")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_all_unlocks(self) -> List[Dict[str, Any]]:
        """Retrieves all topic-to-topic unlock title mappings."""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT lo_id, unlocked_topic_title FROM lo_unlocks;")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
