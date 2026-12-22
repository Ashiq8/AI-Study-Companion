"""
Submit route handling assessment answer submissions, evaluations, personalized note generation, and second test generation.
"""

from typing import Dict
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException
from database.progress_db import get_session_record, save_session_record
from services.ai.evaluator import evaluate_first_assessment, evaluate_second_assessment
from services.ai.rewriter import generate_personalized_notes
from services.ai.question_generator import generate_second_assessment
from config import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/assessment", tags=["Submissions & Evaluation"])


class SubmitFirstRequest(BaseModel):
    session_id: str = Field(..., description="Unique session ID")
    answers: Dict[str, str] = Field(..., description="Dictionary mapping question_id -> selected answer (A, B, C, or D)")


class SubmitSecondRequest(BaseModel):
    session_id: str = Field(..., description="Unique session ID")
    answers: Dict[str, str] = Field(..., description="Dictionary mapping question_id -> selected answer (A, B, C, or D)")


@router.post("/submit-first")
async def submit_first_assessment(payload: SubmitFirstRequest):
    """
    Submits and evaluates answers for the 1st assessment.
    Identifies weak topics, retrieves FAISS context, generates personalized study notes, and builds the 2nd quiz.
    """
    session_id = payload.session_id
    record = get_session_record(session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    first_assessment = record.get("first_assessment", {})
    questions = first_assessment.get("questions", [])
    if not questions:
        raise HTTPException(status_code=400, detail="No 1st assessment questions found for session.")

    try:
        # Step 8, 9, 10: Evaluate 1st assessment & identify weak topics
        evaluation = evaluate_first_assessment(questions, payload.answers)
        weak_topics = evaluation.get("weak_topics", [])

        # Step 11 & 12: Retrieve RAG chunks and generate personalized study notes for weak topics ONLY
        personalized_notes = {}
        second_questions = []

        if weak_topics:
            personalized_notes = generate_personalized_notes(weak_topics, session_id)
            # Step 14: Generate 2nd assessment for weak topics
            second_questions = generate_second_assessment(weak_topics, personalized_notes, session_id)
        else:
            logger.info(f"Session {session_id}: No weak topics identified. Perfect score on 1st assessment!")

        # Update session record
        record["first_assessment"]["user_answers"] = payload.answers
        record["first_assessment"]["evaluation"] = evaluation
        record["first_assessment"]["status"] = "completed"
        record["weak_topics"] = weak_topics
        record["personalized_notes"] = personalized_notes
        record["second_assessment"] = {
            "questions": second_questions,
            "user_answers": {},
            "evaluation": None,
            "status": "ready" if weak_topics else "skipped"
        }

        save_session_record(record)

        return {
            "status": "success",
            "session_id": session_id,
            "evaluation": evaluation,
            "weak_topics": weak_topics,
            "personalized_notes": personalized_notes,
            "second_assessment_questions": second_questions
        }

    except Exception as e:
        logger.error(f"Error evaluating 1st assessment for {session_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Submission failed: {str(e)}") from e


@router.post("/submit-second")
async def submit_second_assessment(payload: SubmitSecondRequest):
    """
    Submits and evaluates answers for the 2nd targeted assessment.
    Calculates overall improvement metrics and updates progress database.
    """
    session_id = payload.session_id
    record = get_session_record(session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    first_evaluation = record.get("first_assessment", {}).get("evaluation")
    if not first_evaluation:
        raise HTTPException(status_code=400, detail="1st assessment must be completed before submitting 2nd assessment.")

    second_assessment = record.get("second_assessment", {})
    second_questions = second_assessment.get("questions", [])

    if not second_questions:
        # If student had no weak topics, return perfect score report
        return {
            "status": "success",
            "session_id": session_id,
            "message": "No weak topics were flagged for 2nd assessment.",
            "improvement_report": {
                "first_score": first_evaluation.get("overall_score"),
                "second_score": "N/A",
                "improvement_percentage": 0.0,
                "improved_topics": [],
                "still_weak_topics": [],
                "recommendations": "Mastery confirmed on 1st assessment. No remediation needed!"
            }
        }

    try:
        # Step 15 & 16: Evaluate 2nd assessment & generate improvement report
        improvement_report = evaluate_second_assessment(second_questions, payload.answers, first_evaluation)

        # Step 17: Save complete progress to database
        record["second_assessment"]["user_answers"] = payload.answers
        record["second_assessment"]["evaluation"] = improvement_report
        record["second_assessment"]["status"] = "completed"
        record["final_score"] = improvement_report.get("final_combined_score")
        record["improvement_percentage"] = improvement_report.get("improvement_percentage")

        save_session_record(record)

        return {
            "status": "success",
            "session_id": session_id,
            "improvement_report": improvement_report
        }

    except Exception as e:
        logger.error(f"Error evaluating 2nd assessment for {session_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Second submission failed: {str(e)}") from e
