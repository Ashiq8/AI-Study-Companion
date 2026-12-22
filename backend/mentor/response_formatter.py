import json
from typing import Dict, Any, Optional
from mentor.models import MentorResponse
from curriculum.utils import extract_json_from_text

class MentorResponseFormatter:
    def __init__(self):
        pass

    def format_response(self, raw_llm_text: str) -> MentorResponse:
        """
        Parses the Socratic LLM output. Extracts and structures JSON blocks,
        falling back to default templates if parsing fails.
        """
        parsed = extract_json_from_text(raw_llm_text)
        
        if parsed and isinstance(parsed, dict):
            # Clean and ensure fields exist
            return MentorResponse(
                explanation=parsed.get("explanation") or "I will guide you through this topic.",
                analogy=parsed.get("analogy") or "Consider this topic like a building block in system architecture.",
                example=parsed.get("example") or "We will explore concrete implementations shortly.",
                practice_question=parsed.get("practice_question") or "What is the primary role of this module?",
                suggested_next_step=parsed.get("suggested_next_step") or "Proceed to the next scheduled roadmap step."
            )
            
        # Fallback: treat whole text as explanation
        return MentorResponse(
            explanation=raw_llm_text.strip(),
            analogy="Please review the textbook concept analogies.",
            example="See implementation samples in your roadmap.",
            practice_question="Can you summarize the core concept in your own words?",
            suggested_next_step="Proceed to your dashboard targets."
        )
