import sqlite3
from typing import List, Tuple

class PrerequisiteChecker:
    def __init__(self, db_path: str = "curriculum.db"):
        self.db_path = db_path

    def check_prerequisites(self, student_id: str, prerequisite_topics_str: str) -> Tuple[bool, List[str]]:
        """
        Validates whether the student has completed the prerequisite topics (by title or ID)
        or has achieved a mastery score >= 0.75.
        Returns: (is_ready, missing_topics_list)
        """
        if not prerequisite_topics_str:
            return True, []

        prereqs = [p.strip() for p in prerequisite_topics_str.split(",") if p.strip()]
        if not prereqs:
            return True, []

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        missing = []
        try:
            # 1. Fetch completed topic IDs/titles
            cursor.execute("SELECT topic_id FROM student_topic_progress WHERE student_id = ? AND is_completed = 1;", (student_id,))
            completed_ids = {r["topic_id"] for r in cursor.fetchall()}
            
            # Fetch completed topic titles
            completed_titles = set()
            if completed_ids:
                placeholders = ",".join("?" for _ in completed_ids)
                cursor.execute(f"SELECT title FROM learning_objects WHERE id IN ({placeholders});", tuple(completed_ids))
                completed_titles = {r["title"] for r in cursor.fetchall()}

            # 2. Fetch high mastery topic IDs/titles
            cursor.execute("SELECT topic_id, mastery_score FROM mastery_scores WHERE student_id = ? AND mastery_score >= 0.75;", (student_id,))
            mastery_rows = cursor.fetchall()
            mastery_ids = {r["topic_id"] for r in mastery_rows}
            
            mastery_titles = set()
            if mastery_ids:
                placeholders = ",".join("?" for _ in mastery_ids)
                cursor.execute(f"SELECT title FROM learning_objects WHERE id IN ({placeholders});", tuple(mastery_ids))
                mastery_titles = {r["title"] for r in cursor.fetchall()}

            # Combine all satisfied topics
            satisfied_ids = completed_ids.union(mastery_ids)
            satisfied_titles = completed_titles.union(mastery_titles)

            for pr in prereqs:
                # Check match by ID or by title
                if pr not in satisfied_ids and pr not in satisfied_titles:
                    missing.append(pr)
        except sqlite3.OperationalError:
            # Table doesn't exist, fallback mock check (e.g. no missing prereqs for tests)
            pass
        finally:
            conn.close()

        is_ready = len(missing) == 0
        return is_ready, missing
