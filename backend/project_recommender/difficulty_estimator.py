import sqlite3
from typing import Dict, Any

class ProjectDifficultyEstimator:
    def __init__(self, db_path: str = "curriculum.db"):
        self.db_path = db_path

    def estimate_student_level(self, student_id: str) -> str:
        """
        Estimates the student's project readiness level (Beginner, Intermediate, Advanced, Expert)
        based on cumulative mastery scores and interview averages.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        avg_mastery = 0.0
        avg_interview = 0.0

        try:
            # 1. Calculate average mastery
            cursor.execute("SELECT AVG(mastery_score) as avg_m FROM mastery_scores WHERE student_id = ?;", (student_id,))
            row = cursor.fetchone()
            avg_mastery = row["avg_m"] or 0.0

            # 2. Calculate average interview score
            cursor.execute("SELECT average_score FROM interview_scores WHERE student_id = ?;", (student_id,))
            row = cursor.fetchone()
            avg_interview = row["average_score"] if row else 0.0
        except sqlite3.OperationalError:
            pass
        finally:
            conn.close()

        # Decision tree
        if avg_mastery >= 0.85 or avg_interview >= 8.5:
            return "Expert"
        elif avg_mastery >= 0.7 or avg_interview >= 7.0:
            return "Advanced"
        elif avg_mastery >= 0.4 or avg_interview >= 4.0:
            return "Intermediate"
        else:
            return "Beginner"
