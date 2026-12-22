from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import datetime
import uuid

from roadmap.models import (
    RoadmapResponse, RoadmapItemModel, GenerateRoadmapRequest, UpdateRoadmapItemRequest
)
from roadmap.repository import RoadmapRepository
from roadmap.planner import RoadmapPlanner
from roadmap.scheduler import RoadmapScheduler
from roadmap.recommender import RoadmapRecommender
from roadmap.optimizer import RoadmapOptimizer

# Phase 3 imports
from student.repository import StudentRepository

router = APIRouter(prefix="/roadmap", tags=["Roadmap Generator"])

def get_services():
    db_path = "curriculum.db"
    repo = RoadmapRepository(db_path)
    student_repo = StudentRepository(db_path)
    planner = RoadmapPlanner(db_path)
    scheduler = RoadmapScheduler()
    recommender = RoadmapRecommender(db_path)
    optimizer = RoadmapOptimizer(repo)
    return repo, student_repo, planner, scheduler, recommender, optimizer

@router.post("/generate", response_model=RoadmapResponse)
async def generate_roadmap(request: GenerateRoadmapRequest):
    """
    Generates a personalized study roadmap sequence, schedules calendar dates
    based on study hours, appends style format actions, and archives old versions.
    """
    repo, student_repo, planner, scheduler, recommender, _ = get_services()
    
    # 1. Verify student profile
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    style = student["preferred_learning_style"] or "Reading"
    hours = student["daily_study_hours"] or 1.0

    # 2. Archive existing active roadmap
    repo.supersede_roadmaps(request.student_id)
    
    # 3. Versioning
    version = repo.get_max_version(request.student_id) + 1
    
    # 4. Plan and schedule items
    planned = planner.plan_sequence(request.student_id, request.goal_id)
    if not planned:
        raise HTTPException(
            status_code=400,
            detail="No study topics required. You may have already mastered all topics!"
        )
        
    scheduled = scheduler.schedule_items(planned, hours)
    
    # 5. Populate learning formats and save items
    r_id = f"rm_{uuid.uuid4().hex[:8]}"
    now = datetime.datetime.utcnow().isoformat()
    
    # Create roadmap parent
    repo.create_roadmap(r_id, request.student_id, request.goal_id, version, now)
    
    response_items = []
    for s_item in scheduled:
        item_id = f"ri_{uuid.uuid4().hex[:8]}"
        t_id = s_item["topic_id"]
        
        # Determine format action
        rec_style = recommender.recommend_style(t_id, style)
        
        repo.save_roadmap_item(
            item_id=item_id,
            r_id=r_id,
            t_id=t_id,
            seq=s_item["sequence_number"],
            date=s_item["target_date"],
            status="Unlocked",
            mins=s_item["estimated_minutes"],
            style=rec_style,
            reason=s_item["reason"]
        )
        
        response_items.append(
            RoadmapItemModel(
                id=item_id,
                topic_id=t_id,
                topic_title=s_item["title"],
                sequence_number=s_item["sequence_number"],
                target_date=s_item["target_date"],
                status="Unlocked",
                estimated_minutes=s_item["estimated_minutes"],
                recommended_style=rec_style,
                reason=s_item["reason"]
            )
        )
        
    # Save version record
    repo.save_version(r_id, version, "Initial roadmap generation.", now)
    
    return RoadmapResponse(
        roadmap_id=r_id,
        student_id=request.student_id,
        version=version,
        status="Active",
        items=response_items,
        created_at=now
    )


@router.post("/update")
async def update_roadmap_item(request: UpdateRoadmapItemRequest):
    """
    Updates the completion status of a roadmap task.
    If marked completed, logs progress and triggers calendar optimizations (shifts subsequent items).
    """
    repo, _, _, _, _, optimizer = get_services()
    
    # Verify roadmap item
    active_rm = repo.get_active_roadmap(request.student_id)
    if not active_rm:
        raise HTTPException(status_code=404, detail="Active roadmap not found.")
        
    # Update status
    repo.update_item_status(request.roadmap_item_id, request.status)
    
    if request.status == "Completed":
        today_str = datetime.date.today().strftime("%Y-%m-%d")
        repo.save_progress(
            s_id=request.student_id,
            roadmap_item_id=request.roadmap_item_id,
            minutes=request.actual_minutes_spent or 0,
            date=today_str
        )
        # Shift future schedule items using optimizer
        optimizer.optimize_schedule(request.student_id, request.roadmap_item_id, today_str)
        
    return {"message": "Roadmap item updated and schedule optimized."}

@router.get("/today", response_model=List[RoadmapItemModel])
async def get_today_roadmap_items(student_id: str):
    """Retrieves all incomplete study tasks scheduled for the current date."""
    repo, _, _, _, _, _ = get_services()
    active_rm = repo.get_active_roadmap(student_id)
    if not active_rm:
        return []
        
    items = repo.get_roadmap_items(active_rm["id"])
    today_str = datetime.date.today().strftime("%Y-%m-%d")
    
    today_items = [
        RoadmapItemModel(
            id=i["id"],
            topic_id=i["topic_id"],
            topic_title=i["topic_title"],
            sequence_number=i["sequence_number"],
            target_date=i["target_date"],
            status=i["status"],
            estimated_minutes=i["estimated_minutes"],
            recommended_style=i["recommended_style"],
            reason=i["reason"]
        )
        for i in items if i["target_date"] == today_str and i["status"] != "Completed"
    ]
    return today_items

@router.get("/week", response_model=List[RoadmapItemModel])
async def get_weekly_roadmap_items(student_id: str):
    """Retrieves all incomplete study tasks scheduled for the next 7 days."""
    repo, _, _, _, _, _ = get_services()
    active_rm = repo.get_active_roadmap(student_id)
    if not active_rm:
        return []
        
    items = repo.get_roadmap_items(active_rm["id"])
    
    today = datetime.date.today()
    week_end = today + datetime.timedelta(days=6)
    
    weekly_items = []
    for i in items:
        if i["status"] == "Completed":
            continue
        try:
            item_date = datetime.datetime.strptime(i["target_date"], "%Y-%m-%d").date()
            if today <= item_date <= week_end:
                weekly_items.append(
                    RoadmapItemModel(
                        id=i["id"],
                        topic_id=i["topic_id"],
                        topic_title=i["topic_title"],
                        sequence_number=i["sequence_number"],
                        target_date=i["target_date"],
                        status=i["status"],
                        estimated_minutes=i["estimated_minutes"],
                        recommended_style=i["recommended_style"],
                        reason=i["reason"]
                    )
                )
        except ValueError:
            continue
            
    return weekly_items

@router.get("/{student_id}", response_model=RoadmapResponse)
async def get_student_roadmap(student_id: str):
    """Retrieves the current active study roadmap for a student."""
    repo, student_repo, _, _, _, _ = get_services()
    
    # Check student
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    active_rm = repo.get_active_roadmap(student_id)
    if not active_rm:
        raise HTTPException(status_code=404, detail="No active roadmap found. Please generate one first.")
        
    r_id = active_rm["id"]
    items = repo.get_roadmap_items(r_id)
    
    response_items = [
        RoadmapItemModel(
            id=i["id"],
            topic_id=i["topic_id"],
            topic_title=i["topic_title"],
            sequence_number=i["sequence_number"],
            target_date=i["target_date"],
            status=i["status"],
            estimated_minutes=i["estimated_minutes"],
            recommended_style=i["recommended_style"],
            reason=i["reason"]
        )
        for i in items
    ]
    
    return RoadmapResponse(
        roadmap_id=r_id,
        student_id=student_id,
        version=active_rm["version"],
        status="Active",
        items=response_items,
        created_at=active_rm["created_at"]
    )

@router.post("/regenerate", response_model=RoadmapResponse)
async def regenerate_roadmap(request: GenerateRoadmapRequest):
    """
    Forces dynamic reconstruction of the study plan to adapt to updated preferences,
    goals, or diagnostic assessments.
    """
    return await generate_roadmap(request)
