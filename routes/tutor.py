"""
Tutor route providing endpoints to view weak topics and personalized study notes.
"""

from fastapi import APIRouter, HTTPException
from database.progress_db import get_session_record
from config import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/tutor", tags=["AI Adaptive Tutor"])


@router.get("/notes/{session_id}")
async def get_personalized_notes(session_id: str):
    """
    Retrieves synthesized study notes generated specifically for weak topics.
    """
    record = get_session_record(session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    notes = record.get("personalized_notes", {})
    weak_topics = record.get("weak_topics", [])

    return {
        "status": "success",
        "session_id": session_id,
        "weak_topics": weak_topics,
        "personalized_notes": notes
    }


@router.get("/weak-topics/{session_id}")
async def get_weak_topics(session_id: str):
    """
    Retrieves the list of weak topics identified from the 1st assessment.
    """
    record = get_session_record(session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    return {
        "status": "success",
        "session_id": session_id,
        "weak_topics": record.get("weak_topics", [])
    }
