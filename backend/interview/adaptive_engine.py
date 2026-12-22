from typing import Dict, Any
from interview.repository import InterviewRepository

class InterviewAdaptiveEngine:
    def __init__(self, repository: InterviewRepository):
        self.repository = repository

    def adapt_difficulty(self, session_id: str, last_score: float) -> str:
        """
        Adjusts the active interview difficulty level (Easy, Medium, Hard)
        based on the score of the latest response (evaluated out of 10).
        """
        session = self.repository.get_session(session_id)
        if not session:
            return "Medium"

        current_diff = session["difficulty"]
        next_diff = current_diff

        # Promotion rule: Score >= 7.5 (75%)
        if last_score >= 7.5:
            if current_diff == "Easy":
                next_diff = "Medium"
            elif current_diff == "Medium":
                next_diff = "Hard"
            else:
                next_diff = "Hard"
        # Demotion rule: Score < 4.0 (40%)
        elif last_score < 4.0:
            if current_diff == "Hard":
                next_diff = "Medium"
            elif current_diff == "Medium":
                next_diff = "Easy"
            else:
                next_diff = "Easy"

        # Save difficulty change back to active session
        self.repository.update_session(
            session_id=session_id,
            difficulty=next_diff,
            ended_at=session.get("ended_at"),
            overall_score=session.get("overall_score"),
            status=session["status"]
        )

        return next_diff
