from fastapi import APIRouter, HTTPException
from typing import List, Optional
import datetime

from mentor.models import (
    ChatRequest, ExplainRequest, HintRequest, HintResponse,
    QuizRequest, ReviewRequest, MentorResponse, MentorSessionResponse, MentorMessageModel
)
from mentor.repository import MentorRepository
from mentor.teaching_engine import TeachingEngine
from mentor.explanation_engine import ExplanationEngine
from mentor.hint_engine import HintEngine
from mentor.quiz_engine import QuizEngine

# Phase 3 imports
from student.repository import StudentRepository

router = APIRouter(prefix="/mentor", tags=["AI Mentor Engine"])

def get_services():
    db_path = "curriculum.db"
    repo = MentorRepository(db_path)
    student_repo = StudentRepository(db_path)
    teaching_engine = TeachingEngine(repo)
    explanation_engine = ExplanationEngine(repo)
    hint_engine = HintEngine(repo)
    quiz_engine = QuizEngine(repo)
    return repo, student_repo, teaching_engine, explanation_engine, hint_engine, quiz_engine

@router.post("/chat", response_model=MentorResponse)
async def process_chat(request: ChatRequest):
    """
    Submits a student chat query to the Socratic AI Mentor.
    Retrieves context, formats system instructions, calls LLM, and logs session history.
    """
    _, student_repo, teaching_engine, _, _, _ = get_services()
    
    # Verify student
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        res = teaching_engine.process_chat_turn(
            student_id=request.student_id,
            message_text=request.message_text,
            topic_id=request.topic_id
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat execution failed: {str(e)}")

@router.post("/explain", response_model=MentorResponse)
async def get_topic_explanation(request: ExplainRequest):
    """Generates a style-adapted Socratic explanation for a specific topic."""
    _, student_repo, _, explanation_engine, _, _ = get_services()
    
    # Verify student
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        res = explanation_engine.generate_topic_explanation(
            student_id=request.student_id,
            topic_id=request.topic_id
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Explanation generation failed: {str(e)}")

@router.post("/hint", response_model=HintResponse)
async def get_progressive_hint(request: HintRequest):
    """
    Retrieves the next progressive hint level (Conceptual -> Process -> Solver -> Solution)
    for a practice question.
    """
    _, student_repo, _, _, hint_engine, _ = get_services()
    
    # Verify student
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        res = hint_engine.get_next_hint(
            student_id=request.student_id,
            question_id=request.question_id,
            question_text=request.question_text,
            correct_answer=request.correct_answer
        )
        return HintResponse(
            question_id=res["question_id"],
            hint_level=res["hint_level"],
            hint_text=res["hint_text"],
            is_final_solution=res["is_final_solution"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Hint retrieval failed: {str(e)}")

@router.post("/quiz")
async def get_quiz_question(request: QuizRequest):
    """Drafts a style-aligned practice question for the current study target."""
    _, student_repo, _, _, _, quiz_engine = get_services()
    
    # Verify student
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        res = quiz_engine.generate_practice_question(
            student_id=request.student_id,
            topic_id=request.topic_id
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Quiz question generation failed: {str(e)}")

@router.post("/review")
async def get_session_review(request: ReviewRequest):
    """Analyzes recent session chat and provides gap analysis and next tips."""
    repo, student_repo, _, _, _, _ = get_services()
    
    # Verify student
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    messages = repo.get_messages(request.session_id, limit=20)
    if not messages:
        return {"review": "No dialogue messages logged in this session yet."}
        
    dialogue_str = "\n".join([f"{m['sender']}: {m['message_text']}" for m in messages])
    
    prompt = f"""
You are a Senior AI Learning Coach. Review the following dialogue history between a Student and their Socratic Mentor.
Perform a gap analysis. Identify what concepts the student struggled with and provide a supportive 2-sentence summary feedback statement listing what they should focus on next.

Dialogue History:
{dialogue_str}
"""
    try:
        from llm.llm_service import LLMService
        llm = LLMService()
        review_text = llm.generate(prompt).strip()
        return {"review": review_text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Review summary failed: {str(e)}")

@router.get("/session/{student_id}", response_model=MentorSessionResponse)
async def get_student_session(student_id: str):
    """Retrieves the message logs of the student's active chat session."""
    repo, student_repo, _, _, _, _ = get_services()
    
    # Verify student
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    active_sess = repo.get_active_session(student_id)
    if not active_sess:
        raise HTTPException(status_code=404, detail="No active mentor session found.")
        
    messages = repo.get_messages(active_sess["id"], limit=50)
    
    formatted_messages = [
        MentorMessageModel(
            sender=m["sender"],
            message_text=m["message_text"],
            timestamp=m["timestamp"]
        )
        for m in messages
    ]
    
    return MentorSessionResponse(
        session_id=active_sess["id"],
        student_id=student_id,
        current_topic_id=active_sess["current_topic_id"],
        messages=formatted_messages
    )
