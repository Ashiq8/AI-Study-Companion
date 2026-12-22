import sqlite3
import datetime
from typing import Optional, Dict, Any
from llm.llm_service import LLMService
from mentor.repository import MentorRepository
from curriculum.utils import extract_json_from_text

class HintEngine:
    def __init__(
        self,
        repository: Optional[MentorRepository] = None,
        llm_service: Optional[LLMService] = None
    ):
        self.repository = repository or MentorRepository()
        self.llm = llm_service or LLMService()

    def get_next_hint(self, student_id: str, question_id: str, question_text: str, correct_answer: str) -> Dict[str, Any]:
        """
        Retrieves the next progressive hint level for a practice question.
        Generates and caches 3 levels of hints if not already present.
        Tracks active hint level by counting logged messages in the student's session.
        """
        now = datetime.datetime.utcnow().isoformat()
        
        # 1. Fetch active session
        session = self.repository.create_or_get_session(student_id, None, now)
        session_id = session["id"]

        # 2. Check if hints exist in cache
        hints = self.repository.get_all_hints(question_id)
        if not hints:
            self._generate_and_cache_hints(question_id, question_text, correct_answer)
            hints = self.repository.get_all_hints(question_id)
            
        # 3. Determine how many hints have been served for this question in this session
        conn = sqlite3.connect(self.repository.db_path)
        cursor = conn.cursor()
        match_pattern = f"%[Hint Level % for question {question_id}]%"
        cursor.execute(
            """
            SELECT COUNT(*) FROM mentor_messages 
            WHERE session_id = ? AND sender = 'Mentor' AND message_text LIKE ?;
            """,
            (session_id, match_pattern)
        )
        served_count = cursor.fetchone()[0] or 0
        conn.close()

        hint_level = served_count + 1

        # 4. Resolve the hint text
        is_final = False
        if hint_level == 1:
            hint_text = self.repository.get_hint(question_id, 1) or "Conceptual hint: review core terms."
        elif hint_level == 2:
            hint_text = self.repository.get_hint(question_id, 2) or "Process hint: break the problem down into steps."
        elif hint_level == 3:
            hint_text = self.repository.get_hint(question_id, 3) or "Detailed hint: look closely at the expected output."
        else:
            hint_text = f"Final Solution: The correct answer is '{correct_answer}'."
            is_final = True

        # 5. Log the served hint so the counter increments on subsequent calls
        log_text = f"Mentor: [Hint Level {hint_level} for question {question_id}] - {hint_text}"
        now_mentor = datetime.datetime.utcnow().isoformat()
        self.repository.save_message(session_id, "Mentor", log_text, now_mentor)

        return {
            "question_id": question_id,
            "hint_level": hint_level,
            "hint_text": hint_text,
            "is_final_solution": is_final
        }

    def _generate_and_cache_hints(self, question_id: str, question_text: str, correct_answer: str):
        """Calls Llama3 to generate exactly 3 levels of progressive Socratic hints."""
        prompt = f"""
You are an expert AI Socratic Tutor. Write exactly 3 levels of progressive hints for the following question.
Do NOT reveal the answer in Hint 1 or Hint 2!

Question:
{question_text}

Correct Answer Reference:
{correct_answer}

Instructions:
- Hint Level 1: Conceptual Cue. Provide a subtle hint reminding the student of key concepts, formulas, or rules. Do NOT show steps or calculations.
- Hint Level 2: Scaffolding Process. Break down the steps needed to solve the problem. Guide the student on how to approach the solution.
- Hint Level 3: Concrete Clue. Give a very close clue or show how the calculations start without revealing the final answer.

Return ONLY a valid JSON object matching the JSON Schema. Do not wrap in anything else except a json block.

JSON Schema:
{{
  "hint_1": "Level 1 hint text",
  "hint_2": "Level 2 hint text",
  "hint_3": "Level 3 hint text"
}}
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        
        h1 = "Try thinking about the core concept behind this question."
        h2 = "Recall the steps needed to process this concept."
        h3 = "Look closely at the reference solution logic."
        
        if parsed and isinstance(parsed, dict):
            h1 = parsed.get("hint_1") or h1
            h2 = parsed.get("hint_2") or h2
            h3 = parsed.get("hint_3") or h3
            
        self.repository.save_hint(question_id, 1, h1)
        self.repository.save_hint(question_id, 2, h2)
        self.repository.save_hint(question_id, 3, h3)
