from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class AssessmentQuestionModel(BaseModel):
    id: str = Field(..., description="Question unique ID")
    question_text: str = Field(..., description="Question statement")
    question_type: str = Field(..., description="MCQ, Short Answer, Conceptual, Application")
    choices: Optional[List[str]] = Field(None, description="List of options for MCQs")
    points: int = Field(1, description="Point value of the question")

class AssessmentStartRequest(BaseModel):
    student_id: str
    book_id: str
    topic_id: Optional[str] = Field(None, description="Specific topic ID (null for diagnostic across book)")

class AssessmentStartResponse(BaseModel):
    attempt_id: str
    student_id: str
    topic_id: Optional[str]
    questions: List[AssessmentQuestionModel]

class SubmitAnswerRequest(BaseModel):
    attempt_id: str
    question_id: str
    student_answer: str

class AssessmentSubmitRequest(BaseModel):
    attempt_id: str

class QuestionGradingResult(BaseModel):
    question_id: str
    question_text: str
    question_type: str
    student_answer: str
    correct_answer: str
    points_awarded: float
    max_points: int
    feedback: str

class AssessmentResultResponse(BaseModel):
    attempt_id: str
    student_id: str
    topic_id: Optional[str]
    score: float = Field(..., description="Percentage score (0.0 to 100.0)")
    status: str
    graded_questions: List[QuestionGradingResult]
    summary_feedback: str

class MasteryScoreResponse(BaseModel):
    topic_id: str
    topic_title: str
    mastery_score: float
    updated_at: str

class AttemptHistoryItem(BaseModel):
    attempt_id: str
    topic_title: str
    score: float
    status: str
    created_at: str
