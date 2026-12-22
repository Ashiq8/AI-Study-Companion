"""
Progress route providing historical session logs and performance tracking.
"""

from fastapi import APIRouter, HTTPException
from database.progress_db import load_all_progress, get_session_record
from config import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/progress", tags=["Progress & Analytics"])


@router.get("/history")
async def get_progress_history():
    """
    Returns a list of all historical learning sessions stored in database/progress.json.
    """
    records = load_all_progress()
    summaries = []

    for r in records:
        first_eval = r.get("first_assessment", {}).get("evaluation", {}) or {}
        second_eval = r.get("second_assessment", {}).get("evaluation", {}) or {}

        summaries.append({
            "session_id": r.get("session_id"),
            "filename": r.get("filename"),
            "upload_time": r.get("upload_time"),
            "topics_count": len(r.get("extracted_topics", [])),
            "weak_topics_count": len(r.get("weak_topics", [])),
            "first_percentage": first_eval.get("percentage"),
            "improvement_percentage": r.get("improvement_percentage"),
            "final_score": r.get("final_score")
        })

    return {
        "status": "success",
        "total_sessions": len(summaries),
        "history": summaries
    }


@router.get("/session/{session_id}")
async def get_session_detail(session_id: str):
    """
    Retrieves full progress record for a single session.
    """
    record = get_session_record(session_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    return {
        "status": "success",
        "session": record
    }
