from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import datetime
import sqlite3

from revision.models import (
    RevisionScheduleModel, RevisionItemModel, CompleteReviewRequest,
    RevisionHistoryModel, MemoryScoreResponse
)
from revision.repository import RevisionRepository
from revision.engine import SM2Engine
from revision.generator import RevisionGenerator
from student.repository import StudentRepository

router = APIRouter(prefix="/revision", tags=["Revision Engine (Spaced Repetition)"])

def get_services():
    db_path = "curriculum.db"
    repo = RevisionRepository(db_path)
    student_repo = StudentRepository(db_path)
    generator = RevisionGenerator(db_path)
    return repo, student_repo, generator

@router.post("/generate")
async def generate_revision(student_id: str = Query(...)):
    """Discovers study items and generates/adds new topics to the revision schedule."""
    _, student_repo, generator = get_services()
    
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        generator.generate_review_schedule(student_id)
        return {"message": "Revision schedule generated successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")

@router.get("/today", response_model=List[RevisionItemModel])
async def get_today_reviews(student_id: str = Query(...)):
    """Retrieves all scheduled revision items due on or before today."""
    _, student_repo, generator = get_services()
    
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        return generator.get_today_queue(student_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch review queue: {str(e)}")

@router.post("/complete")
async def complete_review(request: CompleteReviewRequest):
    """
    Saves the student quality feedback (0-5) on a review question.
    Calculates next review dates using SM-2, logs history, and updates retention indices.
    """
    repo, student_repo, _ = get_services()
    
    # 1. Verify student
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    # 2. Get active schedule for topic
    schedule = repo.get_schedule(request.student_id, request.topic_id)
    if not schedule:
        raise HTTPException(status_code=404, detail="Topic review schedule not found.")
        
    try:
        # 3. Calculate SM-2 updates
        new_ef, new_interval, new_reps = SM2Engine.calculate_next_review(
            ease_factor=schedule["ease_factor"],
            interval=schedule["interval"],
            repetitions=schedule["repetitions"],
            quality_score=request.quality_score
        )
        
        today = datetime.date.today()
        today_str = today.strftime("%Y-%m-%d")
        next_review_date = (today + datetime.timedelta(days=new_interval)).strftime("%Y-%m-%d")
        
        # 4. Save schedule
        repo.create_or_update_schedule(
            student_id=request.student_id,
            topic_id=request.topic_id,
            ef=new_ef,
            interval=new_interval,
            reps=new_reps,
            last_date=today_str,
            next_date=next_review_date
        )
        
        # Determine difficulty adapted for logs (conceptual, mini lesson, quiz)
        # Fetch mastery score to know how it was adapted
        conn = sqlite3.connect(repo.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT mastery_score FROM mastery_scores WHERE student_id = ? AND topic_id = ?;", (request.student_id, request.topic_id))
        row = cursor.fetchone()
        mastery = row["mastery_score"] if row else 0.0
        
        adapted = "Quick Quiz" if mastery >= 0.8 else ("Conceptual Review" if mastery >= 0.5 else "Mini Lesson")
        
        # 5. Log review history
        h_id = repo.save_history(
            student_id=request.student_id,
            topic_id=request.topic_id,
            date_str=today_str,
            quality=request.quality_score,
            adapted=adapted,
            mins=request.actual_minutes_spent
        )
        
        # 6. Save attempt detail
        q_text = "Spaced Repetition Recall Test"
        repo.save_attempt(h_id, q_text, request.student_answer, request.is_correct)
        
        # 7. Update memory score / retention index
        ret = SM2Engine.calculate_retention(today_str, new_interval, today_str)
        repo.save_memory_score(request.student_id, request.topic_id, ret, today_str)
        
        # 8. Integrated feedback: if quality score is high, increment mastery!
        if request.quality_score >= 4:
            cursor.execute(
                """
                INSERT INTO mastery_scores (student_id, topic_id, mastery_score, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(student_id, topic_id) DO UPDATE SET
                    mastery_score = MIN(1.0, mastery_score + 0.1),
                    updated_at = excluded.updated_at;
                """,
                (request.student_id, request.topic_id, 0.5, today_str)
            )
            # Check if we can clean weak topics
            cursor.execute("SELECT mastery_score FROM mastery_scores WHERE student_id = ? AND topic_id = ?;", (request.student_id, request.topic_id))
            m_row = cursor.fetchone()
            if m_row and m_row["mastery_score"] >= 0.8:
                cursor.execute("DELETE FROM student_weak_topics WHERE student_id = ? AND topic_id = ?;", (request.student_id, request.topic_id))
            conn.commit()
            
        conn.close()
        
        return {
            "message": "Review completed. Schedule updated.",
            "new_ease_factor": new_ef,
            "new_interval": new_interval,
            "next_review_date": next_review_date
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to record completion: {str(e)}")

@router.get("/history", response_model=List[RevisionHistoryModel])
async def get_revision_history(student_id: str = Query(...)):
    """Retrieves previous review completion logs for a student."""
    repo, student_repo, _ = get_services()
    
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        logs = repo.get_history(student_id)
        return [
            RevisionHistoryModel(
                id=l["id"],
                student_id=l["student_id"],
                topic_id=l["topic_id"],
                topic_title=l["topic_title"],
                review_date=l["review_date"],
                quality_score=l["quality_score"],
                difficulty_adapted=l["difficulty_adapted"],
                actual_minutes_spent=l["actual_minutes_spent"]
            )
            for l in logs
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load history: {str(e)}")

@router.get("/upcoming", response_model=List[RevisionScheduleModel])
async def get_upcoming_reviews(student_id: str = Query(...)):
    """Retrieves all scheduled future revision dates for a student."""
    repo, student_repo, _ = get_services()
    
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        upcoming = repo.get_upcoming_schedules(student_id)
        return [
            RevisionScheduleModel(
                student_id=u["student_id"],
                topic_id=u["topic_id"],
                topic_title=u["topic_title"],
                ease_factor=u["ease_factor"],
                interval=u["interval"],
                repetitions=u["repetitions"],
                last_review_date=u["last_review_date"],
                next_review_date=u["next_review_date"]
            )
            for u in upcoming
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load upcoming schedules: {str(e)}")
