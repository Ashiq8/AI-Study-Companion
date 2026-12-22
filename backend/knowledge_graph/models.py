from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any

class TopicNodeModel(BaseModel):
    id: str = Field(..., description="Unique ID of the topic")
    title: str = Field(..., description="Topic title")
    difficulty: Optional[str] = Field(None, description="Difficulty (Beginner/Intermediate/Advanced)")
    cognitive_load: Optional[str] = Field(None, description="Estimated cognitive load")
    estimated_minutes: Optional[int] = Field(None, description="Study time in minutes")
    page_range: List[Optional[int]] = Field(..., description="[start_page, end_page]")
    concept: Optional[str] = Field(None, description="Core conceptual domain")
    skill: Optional[str] = Field(None, description="Practical skill target")

class TopicDetailsResponse(BaseModel):
    topic: TopicNodeModel
    direct_prerequisites: List[Dict[str, str]] = Field(..., description="List of direct prerequisite topics [{'id': '...', 'title': '...'}]")
    direct_unlocks: List[Dict[str, str]] = Field(..., description="List of direct unlocked topics [{'id': '...', 'title': '...'}]")
    all_transitive_prerequisites: List[Dict[str, str]] = Field(..., description="All recursive prerequisites in topological order")
    all_transitive_unlocks: List[Dict[str, str]] = Field(..., description="All recursive unlocks in topological order")

class GraphAnalysisResponse(BaseModel):
    total_nodes: int
    total_edges: int
    is_acyclic: bool
    cycles: List[List[str]] = Field(default_factory=list, description="List of cycles if detected")
    topological_order: List[str] = Field(default_factory=list, description="Topological ordering of topic titles if acyclic")

class LearningPathResponse(BaseModel):
    target_topic_id: str
    target_topic_title: str
    estimated_total_minutes: int
    path: List[TopicNodeModel] = Field(..., description="Topologically sorted list of topics to learn")

class NextTopicsResponse(BaseModel):
    completed_ids: List[str]
    unlocked_topics: List[TopicNodeModel] = Field(..., description="Topics unlocked and ready to be studied next")
