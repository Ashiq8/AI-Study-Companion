import datetime
import uuid
from typing import Optional, Dict, Any
from student.repository import StudentRepository

class ProgressTracker:
    def __init__(self, repository: Optional[StudentRepository] = None):
        self.repository = repository or StudentRepository()

    def track_topic_progress(self, student_id: str, topic_id: str, confidence_score: float, is_completed: bool = True) -> Dict[str, Any]:
        """
        Records a student's confidence and completion status for a topic.
        Applies rules to flag or unflag weak topics.
        """
        now = datetime.datetime.utcnow().isoformat()
        
        # Save progress
        self.repository.save_topic_progress(
            s_id=student_id,
            t_id=topic_id,
            confidence=confidence_score,
            is_completed=is_completed,
            completed_at=now
        )
        
        # Check weakness rule
        self._evaluate_topic_weakness(student_id, topic_id, confidence_score)
        
        return {
            "student_id": student_id,
            "topic_id": topic_id,
            "confidence_score": confidence_score,
            "is_completed": is_completed,
            "updated_at": now
        }

    def track_study_session(self, student_id: str, topic_id: str, duration_minutes: int, focus_score: float) -> Dict[str, Any]:
        """Records a new learning session."""
        session_id = f"sess_{uuid.uuid4().hex[:8]}"
        now = datetime.datetime.utcnow().isoformat()
        
        self.repository.save_study_session(
            ses_id=session_id,
            s_id=student_id,
            t_id=topic_id,
            duration=duration_minutes,
            focus=focus_score,
            date=now
        )
        
        return {
            "session_id": session_id,
            "student_id": student_id,
            "topic_id": topic_id,
            "duration_minutes": duration_minutes,
            "focus_score": focus_score,
            "session_date": now
        }

    def track_quiz_attempt(self, student_id: str, topic_id: str, score: float, total_questions: int) -> Dict[str, Any]:
        """Records a quiz attempt, triggering weakness evaluations based on scores."""
        attempt_id = f"quiz_{uuid.uuid4().hex[:8]}"
        now = datetime.datetime.utcnow().isoformat()
        
        self.repository.save_quiz_attempt(
            att_id=attempt_id,
            s_id=student_id,
            t_id=topic_id,
            score=score,
            total_questions=total_questions,
            date=now
        )
        
        # Evaluate weakness rule (quiz passing score is 70.0%)
        # Fetch current confidence first
        progress_rows = self.repository.get_topic_progress(student_id)
        current_confidence = 0.5
        for p in progress_rows:
            if p["topic_id"] == topic_id:
                current_confidence = p["confidence_score"]
                break
                
        self._evaluate_topic_weakness(student_id, topic_id, current_confidence)
        
        return {
            "attempt_id": attempt_id,
            "student_id": student_id,
            "topic_id": topic_id,
            "score": score,
            "total_questions": total_questions,
            "attempt_date": now
        }

    def _evaluate_topic_weakness(self, student_id: str, topic_id: str, confidence_score: float):
        """
        Evaluation Rules for Weak Topics:
        - If confidence < 0.6 -> Flagged weak (reason: "Low confidence score (< 0.6)")
        - If latest quiz attempt score < 70% -> Flagged weak (reason: "Low quiz score (< 70%)")
        - Otherwise, if confidence >= 0.6 and latest quiz score is >= 70% (or no quizzes), remove from weak list.
        """
        # Get quiz attempts for this topic
        all_quizzes = self.repository.get_quiz_history(student_id)
        topic_quizzes = [q for q in all_quizzes if q["topic_id"] == topic_id]
        
        latest_quiz_failed = False
        latest_quiz_score = None
        
        if topic_quizzes:
            # Sort by attempt_date descending
            topic_quizzes.sort(key=lambda x: x["attempt_date"], reverse=True)
            latest_quiz = topic_quizzes[0]
            latest_quiz_score = latest_quiz["score"]
            if latest_quiz_score < 70.0:
                latest_quiz_failed = True

        if confidence_score < 0.6:
            reason = f"Low confidence score ({confidence_score:.2f} < 0.60)"
            self.repository.save_weak_topic(student_id, topic_id, confidence_score, reason)
        elif latest_quiz_failed:
            reason = f"Low quiz performance ({latest_quiz_score:.1f}% < 70.0%)"
            self.repository.save_weak_topic(student_id, topic_id, confidence_score, reason)
        else:
            # Unflag weak topic
            self.repository.remove_weak_topic(student_id, topic_id)
