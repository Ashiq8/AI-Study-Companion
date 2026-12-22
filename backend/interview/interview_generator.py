import sqlite3
import json
from typing import Dict, Any, Optional, Tuple
from llm.llm_service import LLMService
from curriculum.utils import extract_json_from_text

class InterviewQuestionGenerator:
    def __init__(self, db_path: str = "curriculum.db", llm_service: Optional[LLMService] = None):
        self.db_path = db_path
        self.llm = llm_service or LLMService()

    def select_topic_and_project(self, student_id: str) -> Tuple[Optional[str], str, str]:
        """
        Discovers a relevant topic and associated project from the database.
        Returns: (topic_id, topic_title, project_name)
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        topic_id = None
        topic_title = "General CS"
        project_name = "Developing FoodHub restaurant system"

        try:
            # 1. Fetch from weak topics list
            try:
                cursor.execute(
                    """
                    SELECT wt.topic_id, lo.title, lo.recommended_project 
                    FROM student_weak_topics wt 
                    JOIN learning_objects lo ON wt.topic_id = lo.id 
                    WHERE wt.student_id = ? LIMIT 1;
                    """,
                    (student_id,)
                )
                row = cursor.fetchone()
                if row:
                    topic_id = row["topic_id"]
                    topic_title = row["title"]
                    project_name = row["recommended_project"] or project_name
            except sqlite3.OperationalError:
                pass

            # 2. Fetch from active roadmap
            if not topic_id:
                try:
                    cursor.execute(
                        """
                        SELECT lo.id, lo.title, lo.recommended_project 
                        FROM roadmap_items ri
                        JOIN learning_roadmaps lr ON ri.roadmap_id = lr.id
                        JOIN learning_objects lo ON ri.topic_id = lo.id
                        WHERE lr.student_id = ? AND lr.status = 'Active' AND ri.status != 'Completed'
                        ORDER BY ri.sequence_number ASC LIMIT 1;
                        """,
                        (student_id,)
                    )
                    row = cursor.fetchone()
                    if row:
                        topic_id = row["id"]
                        topic_title = row["title"]
                        project_name = row["recommended_project"] or project_name
                except sqlite3.OperationalError:
                    pass

            # 3. Fetch default
            if not topic_id:
                try:
                    cursor.execute("SELECT id, title, recommended_project FROM learning_objects LIMIT 1;")
                    row = cursor.fetchone()
                    if row:
                        topic_id = row["id"]
                        topic_title = row["title"]
                        project_name = row["recommended_project"] or project_name
                except sqlite3.OperationalError:
                    pass
        except Exception as e:
            print(f"Error selecting topic: {e}")
        finally:
            conn.close()

        return topic_id, topic_title, project_name

    def generate_question(self, student_id: str, interview_type: str, difficulty: str) -> Dict[str, Any]:
        """
        Generates a realistic interview question using Socratic context and Llama3.
        Supports: Technical Theory, Coding, ML, System Design, Project Discussion.
        """
        topic_id, topic_title, project_name = self.select_topic_and_project(student_id)

        prompt = f"""
You are an expert technical interviewer conducting a '{interview_type}' interview.
Generate a single realistic interview question scaled to '{difficulty}' difficulty.

Topic Context:
- Target Concept: {topic_title}
- Target Project context: {project_name}

Rules for Question Types:
1. Technical Theory: Conceptual questions testing vocabulary, differences, and architectures.
2. Coding: Specify a programming problem, expected parameters, examples, and request code.
3. Machine Learning: Ask about tradeoffs, evaluation metrics, overfitting, or feature engineering.
4. System Design: Ask about scaling a database, caching strategy, microservices, or high-availability.
5. Project Discussion: Ask about how they designed, scaled, tested, or deployed '{project_name}'.

Return ONLY a valid JSON object matching the JSON Schema. Do not wrap in anything else except a json block.

JSON Schema:
{{
  "question_text": "The statement of the interview question.",
  "expected_answer": "Key concepts or code parameters expected in a correct student response.",
  "rubric": "Grading instructions for scoring logic, accuracy, and communication."
}}
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        
        # Fallback values
        fallback = {
            "topic_id": topic_id,
            "question_text": f"Explain the core concept of '{topic_title}' and how it relates to project architecture.",
            "question_type": interview_type,
            "difficulty": difficulty,
            "expected_answer": f"Clear definitions and design considerations of '{topic_title}'.",
            "rubric": "Grade based on accurate terminology and structural correctness."
        }
        
        if parsed and isinstance(parsed, dict) and "question_text" in parsed:
            exp_ans = parsed.get("expected_answer") or fallback["expected_answer"]
            rub = parsed.get("rubric") or fallback["rubric"]
            if isinstance(exp_ans, (list, dict)):
                exp_ans = json.dumps(exp_ans)
            if isinstance(rub, (list, dict)):
                rub = json.dumps(rub)
            return {
                "topic_id": topic_id,
                "question_text": parsed["question_text"],
                "question_type": interview_type,
                "difficulty": difficulty,
                "expected_answer": str(exp_ans),
                "rubric": str(rub)
            }
            
        return fallback
