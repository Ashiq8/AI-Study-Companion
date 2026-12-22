from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class StudentGoalModel(BaseModel):
    id: str = Field(..., description="Goal unique ID")
    goal_text: str = Field(..., description="The study goal text")
    target_date: str = Field(..., description="Target date for completion (YYYY-MM-DD)")
    status: str = Field("Pending", description="Status (Pending/In Progress/Completed)")

class StudentPreferencesModel(BaseModel):
    preferred_learning_style: str = Field(..., description="Preferred format: e.g. Reading, Hands-on, Visual, MCQ")
    daily_study_hours: float = Field(..., description="Target daily study hours")

class StudentProfileModel(BaseModel):
    id: str = Field(..., description="Student unique ID")
    name: str = Field(..., description="Student name")
    email: str = Field(..., description="Student email")
    preferred_learning_style: str = Field("Reading", description="Learning style preference")
    daily_study_hours: float = Field(1.0, description="Daily study target in hours")
    goals: List[StudentGoalModel] = Field(default_factory=list, description="List of learning goals")
    created_at: str
    updated_at: str

class TopicProgressRequest(BaseModel):
    student_id: str = Field(..., description="Student ID")
    topic_id: str = Field(..., description="Learning Object ID")
    confidence_score: float = Field(..., description="Confidence score from 0.0 to 1.0")
    is_completed: bool = Field(True, description="Whether the topic is marked completed")

class StudySessionRequest(BaseModel):
    student_id: str = Field(..., description="Student ID")
    topic_id: str = Field(..., description="Topic studied")
    duration_minutes: int = Field(..., description="Duration in minutes")
    focus_score: float = Field(..., description="Focus score from 0.0 to 1.0")

class QuizAttemptRequest(BaseModel):
    student_id: str = Field(..., description="Student ID")
    topic_id: str = Field(..., description="Topic of the quiz")
    score: float = Field(..., description="Score obtained (0.0 to 100.0)")
    total_questions: int = Field(..., description="Total questions in the quiz")

class StudentDashboardResponse(BaseModel):
    student_id: str
    name: str
    overall_completion_percentage: float
    total_study_time_minutes: int
    completed_topics_count: int
    weak_topics_count: int
    learning_goals: List[StudentGoalModel]
    next_unlocked_topics: List[Any] = Field(default_factory=list, description="List of next recommended topics from the graph")

class StudentAnalyticsResponse(BaseModel):
    student_id: str
    average_confidence: float
    total_study_time_minutes: int
    completion_rate: float
    sessions_count: int
    quiz_attempts_count: int
    average_quiz_score: float
    weak_topics: List[Dict[str, Any]] = Field(default_factory=list, description="Details of weak topics")
    study_time_distribution_by_difficulty: Dict[str, int] = Field(default_factory=dict, description="Minutes studied by difficulty level")
