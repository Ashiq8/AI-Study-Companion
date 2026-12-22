from typing import Dict

class InterviewRubricEngine:
    @staticmethod
    def get_default_rubric_scores() -> Dict[str, float]:
        """Returns standard baseline scores for rubric criteria."""
        return {
            "technical_accuracy": 5.0,
            "communication": 5.0,
            "logical_thinking": 5.0,
            "problem_solving": 5.0,
            "confidence": 5.0,
            "completeness": 5.0
        }
