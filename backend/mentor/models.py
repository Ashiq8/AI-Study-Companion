from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class MentorMessageModel(BaseModel):
    sender: str = Field(..., description="Student or Mentor")
    message_text: str = Field(..., description="The chat text")
    timestamp: str

class MentorSessionResponse(BaseModel):
    session_id: str
    student_id: str
    current_topic_id: Optional[str]
    messages: List[MentorMessageModel]

class ChatRequest(BaseModel):
    student_id: str
    message_text: str
    topic_id: Optional[str] = Field(None, description="Topic context")

class ExplainRequest(BaseModel):
    student_id: str
    topic_id: str

class HintRequest(BaseModel):
    student_id: str
    question_id: str
    question_text: str
    correct_answer: str

class HintResponse(BaseModel):
    question_id: str
    hint_level: int
    hint_text: str
    is_final_solution: bool

class QuizRequest(BaseModel):
    student_id: str
    topic_id: str

class ReviewRequest(BaseModel):
    student_id: str
    session_id: str

class MentorResponse(BaseModel):
    explanation: str
    analogy: str
    example: str
    practice_question: str
    suggested_next_step: str
