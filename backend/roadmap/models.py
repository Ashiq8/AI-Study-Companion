from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class RoadmapItemModel(BaseModel):
    id: str = Field(..., description="Roadmap item unique ID")
    topic_id: str = Field(..., description="Learning Object ID")
    topic_title: str = Field(..., description="Topic Title")
    sequence_number: int = Field(..., description="Sorting order in roadmap")
    target_date: str = Field(..., description="Scheduled date (YYYY-MM-DD)")
    status: str = Field("Unlocked", description="Locked/Unlocked/Completed")
    estimated_minutes: int = Field(..., description="Duration budget")
    recommended_style: str = Field(..., description="Style recommendation")
    reason: str = Field(..., description="Contextual explanation for user")

class RoadmapResponse(BaseModel):
    roadmap_id: str = Field(..., description="Roadmap unique ID")
    student_id: str = Field(..., description="Student associated ID")
    version: int = Field(1, description="Version incremental index")
    status: str = Field("Active", description="Active or Superseded")
    items: List[RoadmapItemModel] = Field(default_factory=list, description="Roadmap items list")
    created_at: str

class GenerateRoadmapRequest(BaseModel):
    student_id: str = Field(..., description="Student ID")
    goal_id: Optional[str] = Field(None, description="Specific goal target (optional)")

class UpdateRoadmapItemRequest(BaseModel):
    student_id: str = Field(..., description="Student ID")
    roadmap_item_id: str = Field(..., description="Roadmap Item ID")
    status: str = Field("Completed", description="Completed or Unlocked")
    actual_minutes_spent: Optional[int] = Field(0, description="Time spent in study")
