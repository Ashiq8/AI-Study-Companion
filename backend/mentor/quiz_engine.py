import sqlite3
from typing import Optional, Dict, Any
from llm.llm_service import LLMService
from mentor.repository import MentorRepository
from mentor.context_builder import MentorContextBuilder
from curriculum.utils import extract_json_from_text

class QuizEngine:
    def __init__(
        self,
        repository: Optional[MentorRepository] = None,
        llm_service: Optional[LLMService] = None,
        context_builder: Optional[MentorContextBuilder] = None
    ):
        self.repository = repository or MentorRepository()
        self.llm = llm_service or LLMService()
        self.context_builder = context_builder or MentorContextBuilder(self.repository.db_path)

    def generate_practice_question(self, student_id: str, topic_id: str) -> Dict[str, Any]:
        """
        Generates a custom, style-aligned practice question for a specific topic.
        Returns a JSON object detailing the question, type, choices, and answer key.
        """
        context = self.context_builder.build_context(student_id, topic_id)
        style = context["preferred_style"]
        title = context["current_topic"].get("title", "Target Topic")
        concept = context["current_topic"].get("concept", "Core Concept")
        objectives = context["current_topic"].get("objectives", [])

        # Prompt formatting
        prompt = f"""
You are an expert computer science teacher. Generate a single quiz practice question to test a student on the topic: "{title}".
Concept context: {concept}
Topic objectives: {objectives}
Student preferred format: {style}

Instructions:
1. If the preferred format is MCQ, generate a multiple-choice question with exactly 4 options under "choices", specifying the correct option text in "correct_answer".
2. If the preferred format is Hands-on/Practical, generate a coding scenario or troubleshooting task asking the student to write code or identify a bug.
3. If the preferred format is Reading/Visual, generate a conceptual question testing logical flows.
4. Return ONLY a valid JSON object matching the JSON Schema. Do not wrap in anything else except a json block.

JSON Schema:
{{
  "question_text": "Write the question statement here.",
  "question_type": "MCQ or Conceptual or Hands-on",
  "choices": ["Choice A", "Choice B", "Choice C", "Choice D"], -- Null if not MCQ
  "correct_answer": "Specify the exact answer key, option, or perfect response description."
}}
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        
        # Fallbacks
        fallback = {
            "question_text": f"Can you explain the main goal of {title} in your own words?",
            "question_type": "Conceptual",
            "choices": None,
            "correct_answer": f"Clear description of {title} features."
        }
        
        if parsed and isinstance(parsed, dict) and "question_text" in parsed:
            return {
                "question_text": parsed["question_text"],
                "question_type": parsed.get("question_type") or "Conceptual",
                "choices": parsed.get("choices"),
                "correct_answer": parsed.get("correct_answer") or "Check textbook concept."
            }
            
        return fallback
