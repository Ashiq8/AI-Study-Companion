import datetime
from typing import Optional
from assessment.repository import AssessmentRepository
from student.progress_tracker import ProgressTracker
from student.repository import StudentRepository

class MasteryEngine:
    def __init__(
        self,
        repository: Optional[AssessmentRepository] = None,
        student_repo: Optional[StudentRepository] = None,
        progress_tracker: Optional[ProgressTracker] = None
    ):
        self.repository = repository or AssessmentRepository()
        self.student_repo = student_repo or StudentRepository()
        self.tracker = progress_tracker or ProgressTracker(self.student_repo)

    def update_mastery(self, student_id: str, topic_id: str, score_obtained: float, total_questions: int):
        """
        Updates the mastery score for a topic, triggers Phase 3 progress and quiz
        logging, and persists the transaction in the adaptive learning history.
        """
        now = datetime.datetime.utcnow().isoformat()
        
        # Calculate new mastery score (0.0 to 1.0)
        mastery = score_obtained / 100.0
        mastery = min(1.0, max(0.0, mastery))
        
        # 1. Fetch prior confidence score from progress to log in history
        prior_progress = self.student_repo.get_topic_progress(student_id)
        prior_confidence = 0.5
        for p in prior_progress:
            if p["topic_id"] == topic_id:
                prior_confidence = p["confidence_score"]
                break
                
        # 2. Persist mastery score in the assessment table
        self.repository.save_mastery_score(
            s_id=student_id,
            t_id=topic_id,
            score=mastery,
            updated_at=now
        )
        
        # 3. Trigger Phase 3 Progress Tracker (saves new confidence = mastery)
        self.tracker.track_topic_progress(
            student_id=student_id,
            topic_id=topic_id,
            confidence_score=mastery,
            is_completed=True
        )
        
        # 4. Trigger Phase 3 Quiz Attempt (saves quiz attempt, running weak topic checks!)
        self.tracker.track_quiz_attempt(
            student_id=student_id,
            topic_id=topic_id,
            score=score_obtained,
            total_questions=total_questions
        )
        
        # 5. Persist transition record in adaptive history
        self.repository.save_adaptive_history(
            s_id=student_id,
            t_id=topic_id,
            conf_before=prior_confidence,
            conf_after=mastery,
            score=score_obtained,
            date=now
        )
