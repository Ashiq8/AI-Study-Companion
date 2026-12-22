from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class RevisionScheduleModel(BaseModel):
    student_id: str
    topic_id: str
    topic_title: str
    ease_factor: float
    interval: int
    repetitions: int
    last_review_date: Optional[str]
    next_review_date: str

class RevisionItemModel(BaseModel):
    topic_id: str
    topic_title: str
    difficulty_adapted: str # Quick Quiz, Conceptual Review, Mini Lesson
    review_content: Dict[str, Any] # Analogy, example, explanations
    practice_question: Dict[str, Any] # Generated quiz question
    ease_factor: float
    interval: int
    repetitions: int

class CompleteReviewRequest(BaseModel):
    student_id: str
    topic_id: str
    quality_score: int = Field(..., ge=0, le=5, description="SM-2 quality grade (0 to 5)")
    actual_minutes_spent: int = 0
    student_answer: Optional[str] = None
    is_correct: Optional[bool] = None

class RevisionHistoryModel(BaseModel):
    id: str
    student_id: str
    topic_id: str
    topic_title: str
    review_date: str
    quality_score: int
    difficulty_adapted: str
    actual_minutes_spent: int

class MemoryScoreResponse(BaseModel):
    student_id: str
    topic_id: str
    retention_index: float
    last_calculated: str
