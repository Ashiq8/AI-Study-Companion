import datetime
import uuid
from typing import Optional, List
from student.repository import StudentRepository
from student.models import StudentProfileModel, StudentGoalModel, StudentPreferencesModel
from curriculum.utils import generate_stable_id

class StudentProfileService:
    def __init__(self, repository: Optional[StudentRepository] = None):
        self.repository = repository or StudentRepository()

    def create_profile(self, name: str, email: str, preferred_learning_style: str = "Reading", daily_study_hours: float = 1.0) -> StudentProfileModel:
        """Creates a new student profile. Email is used to generate a stable ID."""
        s_id = generate_stable_id("student", email)
        
        # Check if already exists
        existing = self.repository.get_student(s_id)
        if existing:
            return self.get_profile(s_id)

        now = datetime.datetime.utcnow().isoformat()
        self.repository.create_student(
            s_id=s_id,
            name=name,
            email=email,
            style=preferred_learning_style,
            hours=daily_study_hours,
            created_at=now
        )
        
        return StudentProfileModel(
            id=s_id,
            name=name,
            email=email,
            preferred_learning_style=preferred_learning_style,
            daily_study_hours=daily_study_hours,
            goals=[],
            created_at=now,
            updated_at=now
        )

    def get_profile(self, student_id: str) -> Optional[StudentProfileModel]:
        """Retrieves student profile including goals."""
        student = self.repository.get_student(student_id)
        if not student:
            return None
            
        goals_raw = self.repository.get_goals(student_id)
        goals = [
            StudentGoalModel(
                id=g["id"],
                goal_text=g["goal_text"],
                target_date=g["target_date"],
                status=g["status"]
            )
            for g in goals_raw
        ]
        
        return StudentProfileModel(
            id=student["id"],
            name=student["name"],
            email=student["email"],
            preferred_learning_style=student["preferred_learning_style"],
            daily_study_hours=student["daily_study_hours"],
            goals=goals,
            created_at=student["created_at"],
            updated_at=student["updated_at"]
        )

    def update_profile(self, student_id: str, name: str, email: str) -> Optional[StudentProfileModel]:
        """Updates basic student name/email."""
        student = self.repository.get_student(student_id)
        if not student:
            return None
            
        now = datetime.datetime.utcnow().isoformat()
        self.repository.update_student(student_id, name, email, now)
        return self.get_profile(student_id)

    def update_preferences(self, student_id: str, style: str, hours: float) -> Optional[StudentProfileModel]:
        """Updates learning style preference and daily study target."""
        student = self.repository.get_student(student_id)
        if not student:
            return None
            
        now = datetime.datetime.utcnow().isoformat()
        self.repository.update_preferences(student_id, style, hours, now)
        return self.get_profile(student_id)

    def add_goal(self, student_id: str, goal_text: str, target_date: str) -> Optional[StudentGoalModel]:
        """Adds a new learning goal to a student profile."""
        student = self.repository.get_student(student_id)
        if not student:
            return None
            
        g_id = f"goal_{uuid.uuid4().hex[:8]}"
        status = "Pending"
        self.repository.add_goal(g_id, student_id, goal_text, target_date, status)
        
        return StudentGoalModel(
            id=g_id,
            goal_text=goal_text,
            target_date=target_date,
            status=status
        )
