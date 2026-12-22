"""
Progress DB module for saving and loading session records into database/progress.json.
"""

import json
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from config import PROGRESS_FILE, get_logger

logger = get_logger(__name__)


def load_all_progress() -> List[Dict[str, Any]]:
    """
    Loads all progress records from database/progress.json.

    Returns:
        List[Dict[str, Any]]: List of session records.
    """
    if not PROGRESS_FILE.exists():
        return []
    try:
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
    except Exception as e:
        logger.error(f"Error reading progress file {PROGRESS_FILE}: {str(e)}", exc_info=True)
        return []


def save_session_record(record: Dict[str, Any]) -> bool:
    """
    Saves or updates a session progress record in database/progress.json.

    Args:
        record (Dict[str, Any]): Session progress dictionary containing session_id and metadata.

    Returns:
        bool: True if saved successfully.
    """
    records = load_all_progress()
    session_id = record.get("session_id")

    if not session_id:
        logger.error("Cannot save record without session_id!")
        return False

    # Ensure upload timestamp
    if "upload_time" not in record:
        record["upload_time"] = datetime.now(timezone.utc).isoformat()

    # Update existing record or append new one
    existing_index = None
    for i, r in enumerate(records):
        if r.get("session_id") == session_id:
            existing_index = i
            break

    if existing_index is not None:
        records[existing_index].update(record)
    else:
        records.append(record)

    try:
        with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, ensure_ascii=False)
        logger.info(f"Session record saved for session_id: {session_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to write session record to {PROGRESS_FILE}: {str(e)}", exc_info=True)
        return False


def get_session_record(session_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves a single session record by session_id.

    Args:
        session_id (str): Unique session identifier.

    Returns:
        Optional[Dict[str, Any]]: Session payload or None if not found.
    """
    records = load_all_progress()
    for r in records:
        if r.get("session_id") == session_id:
            return r
    return None
