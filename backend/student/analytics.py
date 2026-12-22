import sqlite3
from typing import Dict, Any, List, Optional
from student.repository import StudentRepository

class StudentAnalytics:
    def __init__(self, repository: Optional[StudentRepository] = None):
        self.repository = repository or StudentRepository()

    def get_analytics(self, student_id: str) -> Dict[str, Any]:
        """
        Computes detailed learning analytics for the student.
        Retrieves total completion rate, average confidence, weak topics,
        and study time distribution by difficulty level.
        """
        conn = sqlite3.connect(self.repository.db_path)
        conn.row_factory = sqlite3.Row
        
        try:
            cursor = conn.cursor()
            
            # 1. Total Topics Count
            cursor.execute("SELECT COUNT(*) as total FROM learning_objects;")
            total_topics = cursor.fetchone()["total"] or 0
            
            # 2. Completed Topics Count
            cursor.execute(
                "SELECT COUNT(*) as completed FROM student_topic_progress WHERE student_id = ? AND is_completed = 1;",
                (student_id,)
            )
            completed_topics = cursor.fetchone()["completed"] or 0
            
            completion_rate = (completed_topics / total_topics) if total_topics > 0 else 0.0
            
            # 3. Average Confidence
            cursor.execute(
                "SELECT AVG(confidence_score) as avg_conf FROM student_topic_progress WHERE student_id = ?;",
                (student_id,)
            )
            avg_confidence = cursor.fetchone()["avg_conf"] or 0.0
            
            # 4. Study Sessions Stats
            cursor.execute(
                "SELECT COUNT(*) as cnt, SUM(duration_minutes) as total_min FROM student_study_sessions WHERE student_id = ?;",
                (student_id,)
            )
            sess_row = cursor.fetchone()
            sessions_count = sess_row["cnt"] or 0
            total_study_time = sess_row["total_min"] or 0
            
            # 5. Quiz History Stats
            cursor.execute(
                "SELECT COUNT(*) as cnt, AVG(score) as avg_score FROM student_quiz_history WHERE student_id = ?;",
                (student_id,)
            )
            quiz_row = cursor.fetchone()
            quiz_count = quiz_row["cnt"] or 0
            avg_quiz_score = quiz_row["avg_score"] or 0.0
            
            # 6. Weak Topics Details
            cursor.execute(
                """
                SELECT wt.topic_id, lo.title, wt.confidence_score, wt.reason 
                FROM student_weak_topics wt 
                JOIN learning_objects lo ON wt.topic_id = lo.id 
                WHERE wt.student_id = ?;
                """,
                (student_id,)
            )
            weak_topics = [dict(row) for row in cursor.fetchall()]
            
            # 7. Study Time distribution by difficulty
            cursor.execute(
                """
                SELECT lo.difficulty, SUM(ss.duration_minutes) as mins 
                FROM student_study_sessions ss 
                JOIN learning_objects lo ON ss.topic_id = lo.id 
                WHERE ss.student_id = ? 
                GROUP BY lo.difficulty;
                """,
                (student_id,)
            )
            dist_rows = cursor.fetchall()
            study_time_dist = {"Beginner": 0, "Intermediate": 0, "Advanced": 0}
            for row in dist_rows:
                diff = row["difficulty"]
                if diff in study_time_dist:
                    study_time_dist[diff] = row["mins"] or 0

            return {
                "student_id": student_id,
                "average_confidence": round(avg_confidence, 2),
                "total_study_time_minutes": total_study_time,
                "completion_rate": round(completion_rate * 100, 1),
                "sessions_count": sessions_count,
                "quiz_attempts_count": quiz_count,
                "average_quiz_score": round(avg_quiz_score, 1),
                "weak_topics": weak_topics,
                "study_time_distribution_by_difficulty": study_time_dist
            }
            
        finally:
            conn.close()
            
    def get_overall_completion_percentage(self, student_id: str) -> float:
        """Helper to get completion percentage directly for dashboard."""
        conn = sqlite3.connect(self.repository.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM learning_objects;")
            total = cursor.fetchone()[0] or 0
            if total == 0:
                return 0.0
            cursor.execute(
                "SELECT COUNT(*) FROM student_topic_progress WHERE student_id = ? AND is_completed = 1;",
                (student_id,)
            )
            completed = cursor.fetchone()[0] or 0
            return round((completed / total) * 100, 1)
        finally:
            conn.close()
