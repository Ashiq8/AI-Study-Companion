import json
from typing import Dict, Any, Optional
from llm.llm_service import LLMService
from interview.rubric_engine import InterviewRubricEngine
from curriculum.utils import extract_json_from_text

class InterviewEvaluator:
    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()

    def evaluate_response(
        self,
        question_text: str,
        expected_answer: str,
        student_answer: str,
        rubric: str,
        question_type: str
    ) -> Dict[str, Any]:
        """
        Uses Llama3 to semantically evaluate student answers.
        Scores technical accuracy, communication, logic, problem solving, confidence, completeness.
        For coding questions, specifically comments on time/space complexity, readability, and optimization.
        """
        prompt = f"""
You are an expert technical interviewer. Evaluate the student's response to the following question.

Question details:
- Type: {question_type}
- Question Text: {question_text}
- Expected Answer Reference: {expected_answer}
- Student's Answer: {student_answer}
- Target Rubric Instructions: {rubric}

Please grade the student's answer on a scale of 0.0 to 10.0 for the following criteria:
1. Technical Accuracy (correctness of definitions, code syntax, or logical algorithms)
2. Communication (clarity, structuring of explanations)
3. Logical Thinking (soundness of arguments, step-by-step reasoning)
4. Problem Solving (handling edge cases, O(N) complexity constraints, system designs)
5. Confidence (word choice, clear assurance)
6. Completeness (fully addresses all parts of the question prompt)

Also provide an Overall Score (0.0 to 10.0) representing their performance, and a detailed constructive paragraph review ("llm_feedback").
If it is a coding question, evaluate correctness, time/space complexity, readability, and optimization.

Return ONLY a valid JSON object matching the JSON Schema. Do not wrap in anything else except a json block.

JSON Schema:
{{
  "technical_accuracy": 7.5,
  "communication": 8.0,
  "logical_thinking": 7.0,
  "problem_solving": 6.5,
  "confidence": 8.0,
  "completeness": 7.0,
  "overall_score": 7.3,
  "llm_feedback": "Detailed paragraph detailing what was correct, complexity calculations, and readability suggestions."
}}
"""
        response_text = self.llm.generate(prompt)
        parsed = extract_json_from_text(response_text)
        
        # Fallback evaluation on parse fail
        default_rubric = InterviewRubricEngine.get_default_rubric_scores()
        fallback = {
            "technical_accuracy": default_rubric["technical_accuracy"],
            "communication": default_rubric["communication"],
            "logical_thinking": default_rubric["logical_thinking"],
            "problem_solving": default_rubric["problem_solving"],
            "confidence": default_rubric["confidence"],
            "completeness": default_rubric["completeness"],
            "overall_score": 5.0,
            "llm_feedback": "Your response was recorded. Focus on describing details, structures, and complexity parameters."
        }
        
        if parsed and isinstance(parsed, dict) and "overall_score" in parsed:
            # Ensure all keys exist
            return {
                "technical_accuracy": float(parsed.get("technical_accuracy") or fallback["technical_accuracy"]),
                "communication": float(parsed.get("communication") or fallback["communication"]),
                "logical_thinking": float(parsed.get("logical_thinking") or fallback["logical_thinking"]),
                "problem_solving": float(parsed.get("problem_solving") or fallback["problem_solving"]),
                "confidence": float(parsed.get("confidence") or fallback["confidence"]),
                "completeness": float(parsed.get("completeness") or fallback["completeness"]),
                "overall_score": float(parsed["overall_score"]),
                "llm_feedback": parsed.get("llm_feedback") or fallback["llm_feedback"]
            }
            
        return fallback
