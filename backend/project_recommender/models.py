from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class ProjectResponseModel(BaseModel):
    project_id: str
    title: str
    description: str
    difficulty: str
    estimated_duration_hours: int
    required_skills: List[str]
    prerequisite_topics: List[str]
    learning_outcomes: Optional[str]
    career_category: str
    technology_stack: str
    dataset_name: Optional[str]
    github_template_url: Optional[str]
    portfolio_value_score: float
    confidence_score: float
    recommendation_reason: str
    suggested_next_project: Optional[str]

class RecommendRequest(BaseModel):
    student_id: str

class CompleteProjectRequest(BaseModel):
    student_id: str
    project_id: str
    github_submission_url: Optional[str] = None
    student_score: float = Field(..., ge=0.0, le=10.0)

class DatasetRecommendationResponse(BaseModel):
    project_id: str
    dataset_name: str
    dataset_url_or_desc: Optional[str]

class GithubTemplateResponse(BaseModel):
    project_id: str
    repo_url: str
    folder_structure: Optional[str]
    readme_template: Optional[str]
    deployment_template: Optional[str]

class LearningPathNode(BaseModel):
    sequence_number: int
    project_id: str
    title: str
    difficulty: str
    status: str # "Locked", "Unlocked", "Completed"

class LearningPathResponse(BaseModel):
    student_id: str
    path: List[LearningPathNode]

class ProjectAnalyticsResponse(BaseModel):
    student_id: str
    projects_completed: int
    average_difficulty: str
    career_readiness_score: float # percentage 0.0 to 100.0
    portfolio_score: float # cumulative score
    skill_coverage_pct: float
    missing_skills: List[str]
    recommendation_confidence: float
