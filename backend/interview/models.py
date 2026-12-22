from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class StartInterviewRequest(BaseModel):
    student_id: str
    interview_type: str = Field(..., description="Technical Theory, Coding, Machine Learning, System Design, Project Discussion")
    initial_difficulty: str = Field("Medium", description="Easy, Medium, Hard")

class InterviewSessionResponse(BaseModel):
    session_id: str
    student_id: str
    interview_type: str
    difficulty: str
    started_at: str
    status: str

class NextQuestionRequest(BaseModel):
    session_id: str

class InterviewQuestionResponse(BaseModel):
    question_id: str
    session_id: str
    topic_id: Optional[str]
    question_text: str
    question_type: str
    difficulty: str

class SubmitAnswerRequest(BaseModel):
    session_id: str
    question_id: str
    student_answer: str

class AnswerEvaluationResponse(BaseModel):
    score: float
    feedback: str
    next_difficulty: str
    rubric_scores: Dict[str, float]

class HintRequest(BaseModel):
    session_id: str
    question_id: str

class HintResponse(BaseModel):
    question_id: str
    hint_level: int
    hint_text: str
    is_final_solution: bool

class EndInterviewRequest(BaseModel):
    session_id: str

class InterviewReportResponse(BaseModel):
    session_id: str
    student_id: str
    overall_score: float
    strengths: str
    weaknesses: str
    recommended_topics: List[str]
    mentor_comments: str
    history: List[Dict[str, Any]]

class InterviewAnalyticsResponse(BaseModel):
    student_id: str
    average_score: float
    communication_score: float
    technical_score: float
    problem_solving_score: float
    confidence_score: float
    interview_count: int
    strongest_domain: str
    weakest_domain: str
