import sqlite3
from typing import Dict, Any, List

from interview.repository import InterviewRepository

class InterviewAnalytics:
    def __init__(self, repository: InterviewRepository):
        self.repository = repository

    def compile_student_analytics(self, student_id: str) -> Dict[str, Any]:
        """
        Compiles performance metrics, sub-score averages, strongest/weakest domains,
        and improvement trend percentages for a student.
        """
        conn = sqlite3.connect(self.repository.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        stats = {
            "student_id": student_id,
            "average_score": 0.0,
            "communication_score": 0.0,
            "technical_score": 0.0,
            "problem_solving_score": 0.0,
            "confidence_score": 0.0,
            "interview_count": 0,
            "improvement_pct": 0.0,
            "strongest_domain": "Technical Theory",
            "weakest_domain": "System Design",
            "recent_trend": []
        }

        try:
            # 1. Fetch completed sessions count & scores
            cursor.execute(
                """
                SELECT session_id, interview_type, overall_score, started_at 
                FROM interview_sessions 
                WHERE student_id = ? AND status = 'Completed' 
                ORDER BY started_at ASC;
                """,
                (student_id,)
            )
            sessions = [dict(row) for row in cursor.fetchall()]
            stats["interview_count"] = len(sessions)

            if sessions:
                overall_scores = [s["overall_score"] for s in sessions if s["overall_score"] is not None]
                if overall_scores:
                    stats["average_score"] = sum(overall_scores) / len(overall_scores)
                    stats["recent_trend"] = overall_scores[-5:]

                # 2. Calculate improvement percentage (compare first half vs second half)
                n = len(overall_scores)
                if n >= 2:
                    mid = n // 2
                    first_half_avg = sum(overall_scores[:mid]) / mid
                    second_half_avg = sum(overall_scores[mid:]) / (n - mid)
                    if first_half_avg > 0:
                        stats["improvement_pct"] = ((second_half_avg - first_half_avg) / first_half_avg) * 100
                    else:
                        stats["improvement_pct"] = 0.0

                # 3. Strongest and Weakest domains
                cursor.execute(
                    """
                    SELECT interview_type, AVG(overall_score) as avg_type_score 
                    FROM interview_sessions 
                    WHERE student_id = ? AND status = 'Completed' 
                    GROUP BY interview_type;
                    """,
                    (student_id,)
                )
                domain_rows = cursor.fetchall()
                if domain_rows:
                    domains = sorted(domain_rows, key=lambda x: x["avg_type_score"])
                    stats["weakest_domain"] = domains[0]["interview_type"]
                    stats["strongest_domain"] = domains[-1]["interview_type"]

            # 4. Fetch cumulative sub-scores
            cursor.execute("SELECT * FROM interview_scores WHERE student_id = ?;", (student_id,))
            score_row = cursor.fetchone()
            if score_row:
                stats["communication_score"] = score_row["communication_score"] or 0.0
                stats["technical_score"] = score_row["technical_score"] or 0.0
                stats["problem_solving_score"] = score_row["problem_solving_score"] or 0.0
                stats["confidence_score"] = score_row["confidence_score"] or 0.0
            else:
                # default fallback
                stats["communication_score"] = stats["average_score"]
                stats["technical_score"] = stats["average_score"]
                stats["problem_solving_score"] = stats["average_score"]
                stats["confidence_score"] = stats["average_score"]

        except Exception as e:
            print(f"Failed compile student interview analytics: {e}")
        finally:
            conn.close()

        return stats
