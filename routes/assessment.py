"""
Assessment route providing endpoints to fetch 1st and 2nd quiz questions.
"""

from fastapi import APIRouter, HTTPException
from database.progress_db import get_session_record
from config import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/assessment", tags=["Assessments"])


@router.get("/first/{session_id}")
async def get_first_assessment(session_id: str):
    """
    Retrieves the pre-generated 1st assessment MCQs for the given session.
    """
    record = get_session_record(session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    first_assessment = record.get("first_assessment", {})
    questions = first_assessment.get("questions", [])

    return {
        "status": "success",
        "session_id": session_id,
        "topics": record.get("extracted_topics", []),
        "questions": questions
    }


@router.get("/second/{session_id}")
async def get_second_assessment(session_id: str):
    """
    Retrieves the 2nd assessment questions generated specifically for weak topics.
    """
    record = get_session_record(session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    second_assessment = record.get("second_assessment", {})
    questions = second_assessment.get("questions", [])
    weak_topics = record.get("weak_topics", [])

    return {
        "status": "success",
        "session_id": session_id,
        "weak_topics": weak_topics,
        "questions": questions
    }
