import logging
from typing import List, Dict, Any, Tuple, Optional
from llm.llm_service import LLMService
from curriculum.utils import extract_json_from_text

logger = logging.getLogger(__name__)

class AssessmentEvaluator:
    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()

    def evaluate_attempt(
        self,
        questions: List[Dict[str, Any]],
        answers: List[Dict[str, Any]]
    ) -> Tuple[float, List[Dict[str, Any]], str]:
        """
        Grades all student answers. Auto-grades MCQs, and uses Llama3 to grade free-text answers.
        Returns:
            (percentage_score, list_of_graded_questions, overall_feedback)
        """
        # Index answers by question_id
        ans_map = {a["question_id"]: a["student_answer"] for a in answers}
        
        graded_questions = []
        total_max_points = 0
        total_points_awarded = 0.0
        
        for q in questions:
            q_id = q["id"]
            q_text = q["question_text"]
            q_type = q["question_type"]
            max_points = q["points"]
            correct = q["correct_answer"]
            
            total_max_points += max_points
            student_ans = ans_map.get(q_id, "").strip()
            
            # 1. Skip if no answer submitted
            if not student_ans:
                graded_questions.append({
                    "question_id": q_id,
                    "question_text": q_text,
                    "question_type": q_type,
                    "student_answer": "[No Answer Submitted]",
                    "correct_answer": correct,
                    "points_awarded": 0.0,
                    "max_points": max_points,
                    "feedback": "Skipped. No answer was provided."
                })
                continue

            # 2. MCQ Grading (Exact match or case-insensitive contains)
            if q_type.upper() == "MCQ":
                # Clean strings for match
                clean_student = student_ans.lower().strip()
                clean_correct = correct.lower().strip()
                
                is_correct = (clean_student == clean_correct)
                # Also check single letter match (e.g. "a" matches "a. option statement")
                if not is_correct and len(clean_student) == 1:
                    is_correct = clean_correct.startswith(clean_student)
                    
                points = float(max_points) if is_correct else 0.0
                feedback = "Correct! Well done." if is_correct else f"Incorrect. The correct option is: {correct}."
                
                graded_questions.append({
                    "question_id": q_id,
                    "question_text": q_text,
                    "question_type": q_type,
                    "student_answer": student_ans,
                    "correct_answer": correct,
                    "points_awarded": points,
                    "max_points": max_points,
                    "feedback": feedback
                })
                total_points_awarded += points

            # 3. LLM-based Conceptual/Short Answer Grading
            else:
                logger.info(f"Grader invoking LLM to grade free-text question: '{q_text[:30]}...'")
                prompt = f"""
You are an expert AI Exam Grader. Grade the student's answer to the following question.
Provide partial credit where appropriate based on the accuracy, correctness, and completeness of the explanation.

Question:
{q_text}

Maximum Points: {max_points}
Correct Reference Answer Key:
{correct}

Student's Answer:
{student_ans}

Instructions:
1. Grade the answer objectively out of {max_points}. Award a float score (e.g. 1.5, 0.5, or 2.0).
2. Write constructive feedback explaining the score and noting any gaps or misconceptions.
3. Return ONLY a valid JSON object matching the JSON Schema. Do not wrap in anything else except a json block.

JSON Schema:
{{
  "points_awarded": 1.5,
  "feedback": "Explanation of student errors or positive points."
}}
"""
                response_text = self.llm.generate(prompt)
                parsed = extract_json_from_text(response_text)
                
                points = 0.0
                feedback = "Could not parse grading feedback."
                
                if parsed and isinstance(parsed, dict):
                    points = min(float(max_points), max(0.0, float(parsed.get("points_awarded") or 0.0)))
                    feedback = parsed.get("feedback") or "Answer reviewed."
                else:
                    # Heuristic fallback if LLM is down/unparseable
                    if len(student_ans) > 5:
                        points = float(max_points) * 0.5
                        feedback = "System processed fallback grading. Content exists."
                        
                graded_questions.append({
                    "question_id": q_id,
                    "question_text": q_text,
                    "question_type": q_type,
                    "student_answer": student_ans,
                    "correct_answer": correct,
                    "points_awarded": points,
                    "max_points": max_points,
                    "feedback": feedback
                })
                total_points_awarded += points

        # Calculate final percentage
        percentage_score = (total_points_awarded / total_max_points * 100) if total_max_points > 0 else 0.0
        percentage_score = round(percentage_score, 1)
        
        # Summarize feedback using LLM
        summary_prompt = f"""
You are an AI Study Coach. Provide a concise, encouraging 2-sentence summary feedback statement for a student who scored {percentage_score}% on a diagnostic topic assessment.
Briefly tell them what they should focus on.
"""
        overall_feedback = self.llm.generate(summary_prompt).strip()
        
        return percentage_score, graded_questions, overall_feedback
