from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import datetime
import uuid

from interview.models import (
    StartInterviewRequest, InterviewSessionResponse, NextQuestionRequest,
    InterviewQuestionResponse, SubmitAnswerRequest, AnswerEvaluationResponse,
    HintRequest, HintResponse, EndInterviewRequest, InterviewReportResponse,
    InterviewAnalyticsResponse
)
from interview.repository import InterviewRepository
from interview.interview_generator import InterviewQuestionGenerator
from interview.adaptive_engine import InterviewAdaptiveEngine
from interview.evaluator import InterviewEvaluator
from interview.feedback_engine import InterviewFeedbackEngine
from interview.analytics import InterviewAnalytics
from student.repository import StudentRepository
from mentor.hint_engine import HintEngine

router = APIRouter(prefix="/interview", tags=["Adaptive AI Interview Coach"])

def get_services():
    db_path = "curriculum.db"
    repo = InterviewRepository(db_path)
    student_repo = StudentRepository(db_path)
    generator = InterviewQuestionGenerator(db_path)
    adaptive_engine = InterviewAdaptiveEngine(repo)
    evaluator = InterviewEvaluator()
    feedback_engine = InterviewFeedbackEngine(repo)
    analytics_engine = InterviewAnalytics(repo)
    
    from mentor.repository import MentorRepository
    mentor_repo = MentorRepository(db_path)
    hint_engine = HintEngine(mentor_repo)
    
    return repo, student_repo, generator, adaptive_engine, evaluator, feedback_engine, analytics_engine, hint_engine

@router.post("/start", response_model=InterviewSessionResponse)
async def start_interview(request: StartInterviewRequest):
    """Creates a new technical interview session simulation."""
    repo, student_repo, _, _, _, _, _, _ = get_services()
    
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    s_id = f"is_{uuid.uuid4().hex[:8]}"
    now_str = datetime.datetime.utcnow().isoformat()
    
    try:
        session = repo.create_session(
            session_id=s_id,
            student_id=request.student_id,
            interview_type=request.interview_type,
            difficulty=request.initial_difficulty,
            started_at=now_str
        )
        return InterviewSessionResponse(
            session_id=session["session_id"],
            student_id=session["student_id"],
            interview_type=session["interview_type"],
            difficulty=session["difficulty"],
            started_at=session["started_at"],
            status=session["status"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start interview: {str(e)}")

@router.post("/question", response_model=InterviewQuestionResponse)
async def get_interview_question(request: NextQuestionRequest):
    """Generates the next adaptive question based on the session's active difficulty."""
    repo, _, generator, _, _, _, _, _ = get_services()
    
    session = repo.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
        
    if session["status"] == "Completed":
        raise HTTPException(status_code=400, detail="This interview has already finished.")
        
    try:
        q_data = generator.generate_question(
            student_id=session["student_id"],
            interview_type=session["interview_type"],
            difficulty=session["difficulty"]
        )
        
        q_id = f"iq_{uuid.uuid4().hex[:8]}"
        repo.save_question(
            question_id=q_id,
            session_id=request.session_id,
            topic_id=q_data["topic_id"],
            question_text=q_data["question_text"],
            question_type=q_data["question_type"],
            difficulty=q_data["difficulty"],
            expected_answer=q_data["expected_answer"],
            rubric=q_data["rubric"]
        )
        
        return InterviewQuestionResponse(
            question_id=q_id,
            session_id=request.session_id,
            topic_id=q_data["topic_id"],
            question_text=q_data["question_text"],
            question_type=q_data["question_type"],
            difficulty=q_data["difficulty"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Question generation failed: {str(e)}")

@router.post("/answer", response_model=AnswerEvaluationResponse)
async def submit_interview_answer(request: SubmitAnswerRequest):
    """Evaluates the student response, saves ratings, and adjusts session difficulty."""
    repo, _, _, adaptive_engine, evaluator, _, _, _ = get_services()
    
    session = repo.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
        
    question = repo.get_question(request.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")
        
    try:
        # Evaluate response semantic alignment and complexity
        evaluation = evaluator.evaluate_response(
            question_text=question["question_text"],
            expected_answer=question["expected_answer"],
            student_answer=request.student_answer,
            rubric=question["rubric"],
            question_type=question["question_type"]
        )
        
        score = evaluation["overall_score"]
        now_str = datetime.datetime.utcnow().isoformat()
        
        # Save response logs
        a_id = f"ia_{uuid.uuid4().hex[:8]}"
        repo.save_answer(
            answer_id=a_id,
            question_id=request.question_id,
            student_answer=request.student_answer,
            llm_feedback=evaluation["llm_feedback"],
            score=score,
            answered_at=now_str
        )
        
        # Run difficulty adaptation
        next_diff = adaptive_engine.adapt_difficulty(request.session_id, score)
        
        rubric_scores = {
            "technical_accuracy": evaluation["technical_accuracy"],
            "communication": evaluation["communication"],
            "logical_thinking": evaluation["logical_thinking"],
            "problem_solving": evaluation["problem_solving"],
            "confidence": evaluation["confidence"],
            "completeness": evaluation["completeness"]
        }
        
        return AnswerEvaluationResponse(
            score=score,
            feedback=evaluation["llm_feedback"],
            next_difficulty=next_diff,
            rubric_scores=rubric_scores
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Answer evaluation failed: {str(e)}")

@router.post("/hint", response_model=HintResponse)
async def get_interview_hint(request: HintRequest):
    """Retrieves the next progressive scaffolding hint from the Socratic Mentor."""
    repo, _, _, _, _, _, _, hint_engine = get_services()
    
    session = repo.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
        
    question = repo.get_question(request.question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")
        
    try:
        res = hint_engine.get_next_hint(
            student_id=session["student_id"],
            question_id=request.question_id,
            question_text=question["question_text"],
            correct_answer=question["expected_answer"] or "Explain logical concepts."
        )
        return HintResponse(
            question_id=res["question_id"],
            hint_level=res["hint_level"],
            hint_text=res["hint_text"],
            is_final_solution=res["is_final_solution"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Hint generation failed: {str(e)}")

@router.post("/end", response_model=InterviewReportResponse)
async def end_interview(request: EndInterviewRequest):
    """Concludes the interview, writes summary metrics, and yields full feedback reports."""
    repo, _, _, _, _, feedback_engine, _, _ = get_services()
    
    session = repo.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
        
    try:
        report = feedback_engine.generate_end_report(request.session_id)
        
        # Format QA list for return
        questions = repo.get_questions_by_session(request.session_id)
        answers = repo.get_answers_by_session(request.session_id)
        ans_map = {a["question_id"]: a for a in answers}
        
        history = []
        for q in questions:
            ans = ans_map.get(q["question_id"])
            history.append({
                "question_text": q["question_text"],
                "student_answer": ans["student_answer"] if ans else "Unanswered",
                "llm_feedback": ans["llm_feedback"] if ans else "None",
                "score": ans["score"] if ans else 0.0,
                "difficulty": q["difficulty"]
            })
            
        return InterviewReportResponse(
            session_id=request.session_id,
            student_id=session["student_id"],
            overall_score=report["overall_score"],
            strengths=report["strengths"],
            weaknesses=report["weaknesses"],
            recommended_topics=report["recommended_topics"],
            mentor_comments=report["mentor_comments"],
            history=history
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Concluding session failed: {str(e)}")

@router.get("/history/{student_id}", response_model=List[InterviewSessionResponse])
async def get_student_interview_history(student_id: str):
    """Retrieves all past interview logs for a student."""
    repo, student_repo, _, _, _, _, _, _ = get_services()
    
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        sessions = repo.get_sessions_by_student(student_id)
        return [
            InterviewSessionResponse(
                session_id=s["session_id"],
                student_id=s["student_id"],
                interview_type=s["interview_type"],
                difficulty=s["difficulty"],
                started_at=s["started_at"],
                status=s["status"]
            )
            for s in sessions
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch history: {str(e)}")

@router.get("/report/{session_id}", response_model=InterviewReportResponse)
async def get_interview_report(session_id: str):
    """Retrieves the full report details for a completed session."""
    repo, _, _, _, _, _, _, _ = get_services()
    
    session = repo.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
        
    feedback = repo.get_feedback(session_id)
    if not feedback:
        raise HTTPException(status_code=404, detail="Report feedback not ready yet. End interview first.")
        
    try:
        questions = repo.get_questions_by_session(session_id)
        answers = repo.get_answers_by_session(session_id)
        ans_map = {a["question_id"]: a for a in answers}
        
        history = []
        for q in questions:
            ans = ans_map.get(q["question_id"])
            history.append({
                "question_text": q["question_text"],
                "student_answer": ans["student_answer"] if ans else "Unanswered",
                "llm_feedback": ans["llm_feedback"] if ans else "None",
                "score": ans["score"] if ans else 0.0,
                "difficulty": q["difficulty"]
            })
            
        return InterviewReportResponse(
            session_id=session_id,
            student_id=session["student_id"],
            overall_score=session["overall_score"] or 0.0,
            strengths=feedback["strengths"],
            weaknesses=feedback["weaknesses"],
            recommended_topics=feedback["recommended_topics"].split(",") if feedback["recommended_topics"] else [],
            mentor_comments=feedback["mentor_comments"],
            history=history
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch report: {str(e)}")

@router.get("/analytics/{student_id}", response_model=InterviewAnalyticsResponse)
async def get_student_interview_analytics(student_id: str):
    """Retrieves cumulative score graph parameters and domain balance stats."""
    _, student_repo, _, _, _, _, analytics_engine, _ = get_services()
    
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        analytics = analytics_engine.compile_student_analytics(student_id)
        return InterviewAnalyticsResponse(
            student_id=student_id,
            average_score=analytics["average_score"],
            communication_score=analytics["communication_score"],
            technical_score=analytics["technical_score"],
            problem_solving_score=analytics["problem_solving_score"],
            confidence_score=analytics["confidence_score"],
            interview_count=analytics["interview_count"],
            strongest_domain=analytics["strongest_domain"],
            weakest_domain=analytics["weakest_domain"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load analytics: {str(e)}")
