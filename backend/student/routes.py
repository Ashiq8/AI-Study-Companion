from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Any
import os

from student.models import (
    StudentProfileModel, StudentGoalModel, TopicProgressRequest,
    StudySessionRequest, QuizAttemptRequest, StudentDashboardResponse,
    StudentAnalyticsResponse
)
from student.repository import StudentRepository
from student.profile_service import StudentProfileService
from student.progress_tracker import ProgressTracker
from student.analytics import StudentAnalytics

# Phase 2 imports for dashboard recommender integration
from knowledge_graph.routes import get_graph
from knowledge_graph.path_generator import LearningPathGenerator

router = APIRouter(prefix="/student", tags=["Student Profile"])

class CreateStudentRequest(BaseModel):
    name: str = Field(..., description="Student name")
    email: str = Field(..., description="Student email")
    preferred_learning_style: Optional[str] = Field("Reading", description="Preferred format (e.g. Visual, MCQ)")
    daily_study_hours: Optional[float] = Field(1.0, description="Daily study hours target")

class UpdateStudentRequest(BaseModel):
    student_id: str = Field(..., description="Student ID")
    name: str = Field(..., description="Updated student name")
    email: str = Field(..., description="Updated student email")

class UpdatePreferencesRequest(BaseModel):
    student_id: str = Field(..., description="Student ID")
    preferred_learning_style: str = Field(..., description="Learning style preference")
    daily_study_hours: float = Field(..., description="Daily study hours target")

class AddGoalRequest(BaseModel):
    student_id: str = Field(..., description="Student ID")
    goal_text: str = Field(..., description="Goal text")
    target_date: str = Field(..., description="Target date (YYYY-MM-DD)")

def get_services():
    db_path = "curriculum.db"
    repo = StudentRepository(db_path)
    profile_service = StudentProfileService(repo)
    tracker = ProgressTracker(repo)
    analytics_service = StudentAnalytics(repo)
    return repo, profile_service, tracker, analytics_service

@router.post("/create", response_model=StudentProfileModel)
async def create_student_profile(request: CreateStudentRequest):
    """Creates a new student profile and initializes default preferences."""
    _, profile_service, _, _ = get_services()
    try:
        profile = profile_service.create_profile(
            name=request.name,
            email=request.email,
            preferred_learning_style=request.preferred_learning_style,
            daily_study_hours=request.daily_study_hours
        )
        return profile
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create profile: {str(e)}")

@router.get("/{student_id}", response_model=StudentProfileModel)
async def get_student_profile(student_id: str):
    """Retrieves student profile and goals by student ID."""
    _, profile_service, _, _ = get_services()
    profile = profile_service.get_profile(student_id)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Student profile with ID '{student_id}' not found.")
    return profile

@router.put("/update", response_model=StudentProfileModel)
async def update_student_profile(request: UpdateStudentRequest):
    """Updates student basic name and email properties."""
    _, profile_service, _, _ = get_services()
    profile = profile_service.update_profile(
        student_id=request.student_id,
        name=request.name,
        email=request.email
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found.")
    return profile

@router.post("/preferences", response_model=StudentProfileModel)
async def update_student_preferences(request: UpdatePreferencesRequest):
    """Updates learning style and target study hours preferences."""
    _, profile_service, _, _ = get_services()
    profile = profile_service.update_preferences(
        student_id=request.student_id,
        style=request.preferred_learning_style,
        hours=request.daily_study_hours
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found.")
    return profile

@router.post("/goal", response_model=StudentGoalModel)
async def add_student_goal(request: AddGoalRequest):
    """Adds a target study goal for the student."""
    _, profile_service, _, _ = get_services()
    goal = profile_service.add_goal(
        student_id=request.student_id,
        goal_text=request.goal_text,
        target_date=request.target_date
    )
    if not goal:
        raise HTTPException(status_code=404, detail="Student profile not found.")
    return goal

@router.post("/progress")
async def record_topic_progress(request: TopicProgressRequest):
    """Records completion status and confidence level for a Learning Object."""
    _, _, tracker, _ = get_services()
    try:
        res = tracker.track_topic_progress(
            student_id=request.student_id,
            topic_id=request.topic_id,
            confidence_score=request.confidence_score,
            is_completed=request.is_completed
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/session")
async def record_study_session(request: StudySessionRequest):
    """Logs a completed study session duration and focus level."""
    _, _, tracker, _ = get_services()
    try:
        res = tracker.track_study_session(
            student_id=request.student_id,
            topic_id=request.topic_id,
            duration_minutes=request.duration_minutes,
            focus_score=request.focus_score
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/quiz")
async def record_quiz_attempt(request: QuizAttemptRequest):
    """Logs a quiz attempt and automatically evaluates student weakness criteria."""
    _, _, tracker, _ = get_services()
    try:
        res = tracker.track_quiz_attempt(
            student_id=request.student_id,
            topic_id=request.topic_id,
            score=request.score,
            total_questions=request.total_questions
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboard/get", response_model=StudentDashboardResponse)
async def get_student_dashboard(student_id: str):
    """
    Returns student dashboard metrics including next recommended topics
    retrieved dynamically from the Knowledge Graph.
    """
    repo, profile_service, _, analytics_service = get_services()
    profile = profile_service.get_profile(student_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    completion_pct = analytics_service.get_overall_completion_percentage(student_id)
    
    # Study time sum
    sessions = repo.get_study_sessions(student_id)
    total_minutes = sum(s["duration_minutes"] for s in sessions)
    
    # Counts
    progress = repo.get_topic_progress(student_id)
    completed_topics_count = sum(1 for p in progress if p["is_completed"] == 1)
    
    weak_topics = repo.get_weak_topics(student_id)
    weak_topics_count = len(weak_topics)
    
    # Recommend next topics from Knowledge Graph
    next_topics = []
    try:
        graph = get_graph()
        completed_ids = [p["topic_id"] for p in progress if p["is_completed"] == 1]
        
        generator = LearningPathGenerator()
        unlocked = generator.get_next_topics(graph, completed_ids)
        next_topics = unlocked
    except Exception as ge:
        # Gracefully handle if graph cannot be built (e.g. curriculum db not set up yet)
        print(f"Graph recommendations skipped on dashboard: {ge}")
        
    return StudentDashboardResponse(
        student_id=student_id,
        name=profile.name,
        overall_completion_percentage=completion_pct,
        total_study_time_minutes=total_minutes,
        completed_topics_count=completed_topics_count,
        weak_topics_count=weak_topics_count,
        learning_goals=profile.goals,
        next_unlocked_topics=next_topics
    )

@router.get("/analytics/get", response_model=StudentAnalyticsResponse)
async def get_student_analytics(student_id: str):
    """Returns detailed learning metrics and performance reports."""
    _, profile_service, _, analytics_service = get_services()
    profile = profile_service.get_profile(student_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        report = analytics_service.get_analytics(student_id)
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compile analytics: {str(e)}")
