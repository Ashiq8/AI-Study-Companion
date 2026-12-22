import sqlite3
import logging
import uuid
from typing import List, Dict, Any, Optional
from llm.llm_service import LLMService
from curriculum.utils import extract_json_from_text

logger = logging.getLogger(__name__)

class QuestionGenerator:
    def __init__(self, llm_service: Optional[LLMService] = None, db_path: str = "curriculum.db"):
        self.llm = llm_service or LLMService()
        self.db_path = db_path

    def generate_questions(self, attempt_id: str, topic_id: str) -> List[Dict[str, Any]]:
        """
        Loads topic metadata and asks Llama3 to draft diagnostic questions
        matching the topic's blueprint, objectives, and content.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        try:
            cursor = conn.cursor()
            
            # 1. Fetch topic content and blueprint
            cursor.execute("SELECT title, raw_text FROM learning_objects WHERE id = ?;", (topic_id,))
            lo_row = cursor.fetchone()
            if not lo_row:
                raise ValueError(f"Learning Object ID '{topic_id}' not found.")
                
            title = lo_row["title"]
            raw_text = lo_row["raw_text"]
            
            # Blueprint
            cursor.execute("SELECT * FROM lo_blueprints WHERE lo_id = ?;", (topic_id,))
            bp = cursor.fetchone()
            bp_details = dict(bp) if bp else {"mcqs": 2, "short_answers": 1, "coding_tasks": 1, "projects": 0}
            
            # Objectives
            cursor.execute("SELECT objective FROM lo_objectives WHERE lo_id = ?;", (topic_id,))
            objs = [r["objective"] for r in cursor.fetchall()]
            
            # Mastery criteria
            cursor.execute("SELECT criteria FROM lo_mastery_criteria WHERE lo_id = ?;", (topic_id,))
            criteria = [r["criteria"] for r in cursor.fetchall()]
            
        finally:
            conn.close()

        # Build prompt
        # Summarize raw text if it's too long
        snippet = raw_text[:8000] if len(raw_text) > 8000 else raw_text
        
        prompt = f"""
You are an expert Professor and Exam Author. Draft a diagnostic assessment test for the topic: "{title}".
Use the following learning objectives and blueprint specifications:

Topic Objectives:
{objs}

Mastery Criteria Checklist:
{criteria}

Target Question Counts to Generate:
- MCQs (Multiple Choice): {bp_details.get('mcqs', 2)}
- Short Answer / Conceptual: {bp_details.get('short_answers', 1)}
- Application-based / Coding Tasks: {bp_details.get('coding_tasks', 1)}

Topic Content Reference Snippet:
{snippet}

Instructions:
1. Generate diagnostic questions that directly test the objectives and mastery criteria.
2. For MCQs, provide exactly 4 choices and specify the correct answer option text.
3. For Short Answer/Conceptual/Application, write the question and a clear, descriptive "correct_answer" indicating what a perfect response should cover.
4. Set "points" for each question (MCQ = 1 point, Short/Conceptual = 2 points, Application/Coding = 3 points).
5. Return ONLY a valid JSON list of objects matching the JSON Schema. Do not wrap in anything else except a json block.

JSON Schema:
[
  {{
    "question_text": "Write the question statement here.",
    "question_type": "MCQ",
    "choices": ["Choice A", "Choice B", "Choice C", "Choice D"],
    "correct_answer": "Choice A",
    "points": 1
  }},
  {{
    "question_text": "Write the conceptual question here.",
    "question_type": "Conceptual",
    "choices": null,
    "correct_answer": "Detailed correct response explanation indicating key points.",
    "points": 2
  }}
]
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        
        questions = []
        if parsed and isinstance(parsed, list):
            for i, q in enumerate(parsed):
                if isinstance(q, dict) and "question_text" in q:
                    questions.append({
                        "id": f"q_{attempt_id}_{i+1}",
                        "question_text": q["question_text"],
                        "question_type": q.get("question_type") or "Conceptual",
                        "choices": q.get("choices"),
                        "correct_answer": q.get("correct_answer") or "Check textbook reference.",
                        "points": q.get("points") or 1
                    })
                    
        # Fallback if LLM fails
        if not questions:
            logger.warning(f"Failed to generate questions using LLM for topic '{title}'. Injecting standard templates.")
            questions = [
                {
                    "id": f"q_{attempt_id}_1",
                    "question_text": f"Explain the core concept of {title} in your own words.",
                    "question_type": "Conceptual",
                    "choices": None,
                    "correct_answer": f"Clear explanation of {title} features and applications.",
                    "points": 2
                },
                {
                    "id": f"q_{attempt_id}_2",
                    "question_text": f"What is a common pitfall when implementing {title}?",
                    "question_type": "Short Answer",
                    "choices": None,
                    "correct_answer": "Lack of proper validation or incorrect parameters.",
                    "points": 2
                }
            ]
            
        return questions
