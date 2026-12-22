from fastapi import APIRouter, HTTPException
from typing import List, Optional
import datetime
import uuid
import sqlite3

from assessment.models import (
    AssessmentStartRequest, AssessmentStartResponse, AssessmentQuestionModel,
    SubmitAnswerRequest, AssessmentSubmitRequest, AssessmentResultResponse,
    QuestionGradingResult, MasteryScoreResponse, AttemptHistoryItem
)
from assessment.repository import AssessmentRepository
from assessment.question_generator import QuestionGenerator
from assessment.evaluator import AssessmentEvaluator
from assessment.mastery_engine import MasteryEngine
from assessment.adaptive_engine import AdaptiveAssessmentEngine

# Phase 3 imports to verify student profile exists
from student.repository import StudentRepository

router = APIRouter(prefix="/assessment", tags=["Assessment Engine"])

def get_services():
    db_path = "curriculum.db"
    repo = AssessmentRepository(db_path)
    student_repo = StudentRepository(db_path)
    q_gen = QuestionGenerator(db_path=db_path)
    evaluator = AssessmentEvaluator()
    mastery_eng = MasteryEngine(repo, student_repo)
    adaptive_eng = AdaptiveAssessmentEngine(repo)
    return repo, student_repo, q_gen, evaluator, mastery_eng, adaptive_eng

@router.post("/start", response_model=AssessmentStartResponse)
async def start_assessment(request: AssessmentStartRequest):
    """
    Initializes a new assessment attempt. If topic_id is omitted,
    adaptively recommends the next suitable topic.
    Generates and saves the question set.
    """
    repo, student_repo, q_gen, _, _, adaptive_eng = get_services()
    
    # 1. Verify student profile exists
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(
            status_code=404, 
            detail=f"Student profile with ID '{request.student_id}' not found."
        )
        
    topic_id = request.topic_id
    
    # 2. Adaptive Recommendation if topic_id is omitted
    if not topic_id:
        recommendation = adaptive_eng.recommend_next_assessment(request.student_id)
        topic_id = recommendation["topic_id"]
        if not topic_id:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot start general assessment: {recommendation['reason']}"
            )
            
    # 3. Create attempt record
    attempt_id = f"att_{uuid.uuid4().hex[:8]}"
    now = datetime.datetime.utcnow().isoformat()
    
    try:
        repo.create_attempt(
            att_id=attempt_id,
            student_id=request.student_id,
            book_id=request.book_id,
            topic_id=topic_id,
            status="In Progress",
            created_at=now
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create attempt: {str(e)}")

    # 4. Generate questions dynamically
    try:
        questions = q_gen.generate_questions(attempt_id, topic_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Question generation failed: {str(e)}")
        
    # 5. Save questions in DB
    response_questions = []
    for q in questions:
        repo.save_question(
            q_id=q["id"],
            att_id=attempt_id,
            text=q["question_text"],
            q_type=q["question_type"],
            choices=q["choices"],
            correct=q["correct_answer"],
            points=q["points"]
        )
        # Add to response (excluding correct_answer for security)
        response_questions.append(
            AssessmentQuestionModel(
                id=q["id"],
                question_text=q["question_text"],
                question_type=q["question_type"],
                choices=q["choices"],
                points=q["points"]
            )
        )
        
    return AssessmentStartResponse(
        attempt_id=attempt_id,
        student_id=request.student_id,
        topic_id=topic_id,
        questions=response_questions
    )

@router.post("/answer")
async def submit_answer(request: SubmitAnswerRequest):
    """Saves a student's answer for a specific question in the attempt."""
    repo, _, _, _, _, _ = get_services()
    attempt = repo.get_attempt(request.attempt_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Assessment attempt not found.")
    if attempt["status"] == "Submitted":
        raise HTTPException(status_code=400, detail="Assessment is already submitted and finalized.")
        
    ans_id = f"ans_{uuid.uuid4().hex[:8]}"
    try:
        repo.save_answer(
            ans_id=ans_id,
            attempt_id=request.attempt_id,
            q_id=request.question_id,
            answer=request.student_answer
        )
        return {"message": "Answer saved successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/submit", response_model=AssessmentResultResponse)
async def submit_assessment(request: AssessmentSubmitRequest):
    """
    Submits and grades the assessment. Calculates final score and topic mastery,
    updates student progress/confidence, and checks for weak topics.
    """
    repo, _, _, evaluator, mastery_eng, _ = get_services()
    
    # 1. Load attempt details
    attempt = repo.get_attempt(request.attempt_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Assessment attempt not found.")
    if attempt["status"] == "Submitted":
        raise HTTPException(status_code=400, detail="Assessment is already submitted and graded.")
        
    student_id = attempt["student_id"]
    topic_id = attempt["topic_id"]
    
    # 2. Get questions and student answers
    questions = repo.get_questions(request.attempt_id)
    answers = repo.get_answers(request.attempt_id)
    
    # 3. Grade using evaluator (MCQ matching + LLM free-text checking)
    try:
        score, graded_questions, summary_feedback = evaluator.evaluate_attempt(questions, answers)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Grading failed: {str(e)}")
        
    # 4. Save grades to DB
    for g_q in graded_questions:
        repo.grade_answer(
            att_id=request.attempt_id,
            q_id=g_q["question_id"],
            points=g_q["points_awarded"],
            feedback=g_q["feedback"]
        )
        
    # 5. Finalize attempt score
    now = datetime.datetime.utcnow().isoformat()
    repo.update_attempt_score(request.attempt_id, score, "Submitted", now)
    
    # 6. Update student mastery & profile progress (weak lists, confidence, history)
    try:
        mastery_eng.update_mastery(
            student_id=student_id,
            topic_id=topic_id,
            score_obtained=score,
            total_questions=len(questions)
        )
    except Exception as e:
        # Log error, but don't crash since grading is complete
        print(f"Mastery synchronization failed: {e}")
        
    # Map graded list to Response Model
    response_graded = [
        QuestionGradingResult(
            question_id=g["question_id"],
            question_text=g["question_text"],
            question_type=g["question_type"],
            student_answer=g["student_answer"],
            correct_answer=g["correct_answer"],
            points_awarded=g["points_awarded"],
            max_points=g["max_points"],
            feedback=g["feedback"]
        )
        for g in graded_questions
    ]
    
    return AssessmentResultResponse(
        attempt_id=request.attempt_id,
        student_id=student_id,
        topic_id=topic_id,
        score=score,
        status="Submitted",
        graded_questions=response_graded,
        summary_feedback=summary_feedback
    )

@router.get("/result/{attempt_id}", response_model=AssessmentResultResponse)
async def get_assessment_result(attempt_id: str):
    """Retrieves results and details of a completed assessment attempt."""
    repo, _, _, _, _, _ = get_services()
    attempt = repo.get_attempt(attempt_id)
    if not attempt:
        raise HTTPException(status_code=404, detail="Assessment attempt not found.")
        
    questions = repo.get_questions(attempt_id)
    answers = repo.get_answers(attempt_id)
    ans_map = {a["question_id"]: a for a in answers}
    
    response_graded = []
    for q in questions:
        q_id = q["id"]
        ans = ans_map.get(q_id, {})
        
        response_graded.append(
            QuestionGradingResult(
                question_id=q_id,
                question_text=q["question_text"],
                question_type=q["question_type"],
                student_answer=ans.get("student_answer", "[No Answer Submitted]"),
                correct_answer=q["correct_answer"],
                points_awarded=ans.get("points_awarded", 0.0),
                max_points=q["points"],
                feedback=ans.get("feedback", "No feedback available.")
            )
        )
        
    return AssessmentResultResponse(
        attempt_id=attempt_id,
        student_id=attempt["student_id"],
        topic_id=attempt["topic_id"],
        score=attempt["score"] or 0.0,
        status=attempt["status"],
        graded_questions=response_graded,
        summary_feedback="Review of completed attempt."
    )

@router.get("/history/{student_id}", response_model=List[AttemptHistoryItem])
async def get_student_attempts_history(student_id: str):
    """Retrieves the list of past assessment attempts for a student."""
    repo, student_repo, _, _, _, _ = get_services()
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    history = repo.get_history(student_id)
    return [
        AttemptHistoryItem(
            attempt_id=h["id"],
            topic_title=h["topic_title"],
            score=h["score"] or 0.0,
            status=h["status"],
            created_at=h["created_at"]
        )
        for h in history
    ]

@router.get("/mastery/{student_id}", response_model=List[MasteryScoreResponse])
async def get_student_mastery_scores(student_id: str):
    """Retrieves all topic mastery scores for a student."""
    repo, student_repo, _, _, _, _ = get_services()
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    mastery = repo.get_mastery_scores(student_id)
    return [
        MasteryScoreResponse(
            topic_id=m["topic_id"],
            topic_title=m["topic_title"],
            mastery_score=m["mastery_score"],
            updated_at=m["updated_at"]
        )
        for m in mastery
    ]
