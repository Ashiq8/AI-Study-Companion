import sqlite3
from typing import List, Dict, Any

from project_recommender.repository import ProjectRecommenderRepository
from project_recommender.prerequisite_checker import PrerequisiteChecker
from project_recommender.difficulty_estimator import ProjectDifficultyEstimator

class ProjectMatcher:
    def __init__(self, repository: ProjectRecommenderRepository):
        self.repository = repository
        self.prereq_checker = PrerequisiteChecker(self.repository.db_path)
        self.difficulty_estimator = ProjectDifficultyEstimator(self.repository.db_path)

    def get_ranked_recommendations(self, student_id: str) -> List[Dict[str, Any]]:
        """
        Retrieves all candidate projects, validates prerequisites,
        and scores/ranks them according to student career tracks, difficulty levels, and styles.
        """
        all_projects = self.repository.get_projects()
        completed = {p["project_id"] for p in self.repository.get_completed_projects(student_id)}

        # 1. Fetch student career goal
        conn = sqlite3.connect(self.repository.db_path)
        cursor = conn.cursor()
        goal_text = "AI Engineer"
        try:
            cursor.execute("SELECT goal_text FROM student_goals WHERE student_id = ? LIMIT 1;", (student_id,))
            row = cursor.fetchone()
            if row:
                goal_text = row[0]
        except sqlite3.OperationalError:
            pass
        
        # Fetch preferred style
        style = "Hands-on"
        try:
            cursor.execute("SELECT preferred_learning_style FROM students WHERE id = ?;", (student_id,))
            row = cursor.fetchone()
            if row:
                style = row[0] or style
        except sqlite3.OperationalError:
            pass
        conn.close()

        # 2. Get student estimated difficulty level
        student_level = self.difficulty_estimator.estimate_student_level(student_id)

        eligible = []
        blocked = []

        for proj in all_projects:
            p_id = proj["id"]
            if p_id in completed:
                continue

            # Check prerequisites
            is_ready, missing = self.prereq_checker.check_prerequisites(student_id, proj["prerequisite_topics"])
            
            # Calculate ranking score (0.0 to 100.0)
            score = 10.0 # baseline

            # Career category match
            if proj["career_category"].lower() in goal_text.lower() or goal_text.lower() in proj["career_category"].lower():
                score += 40.0
            
            # Difficulty match
            p_diff = proj["difficulty"]
            if p_diff == student_level:
                score += 30.0
            elif (p_diff == "Beginner" and student_level == "Intermediate") or \
                 (p_diff == "Intermediate" and student_level in ("Beginner", "Advanced")) or \
                 (p_diff == "Advanced" and student_level in ("Intermediate", "Expert")) or \
                 (p_diff == "Expert" and student_level == "Advanced"):
                score += 15.0

            # Learning style matching tech stack
            tech = proj["technology_stack"].lower()
            if "hands-on" in style.lower() and ("fastapi" in tech or "tensorflow" in tech or "scikit" in tech):
                score += 10.0
            elif "visual" in style.lower() and "dashboard" in proj["description"].lower():
                score += 10.0

            # Portfolio value score addition
            score += proj["portfolio_value_score"] * 1.0 # max 10.0

            confidence = min(1.0, score / 100.0)

            # Determine suggested next project (heuristic)
            next_proj_title = None
            # Find a project in same career track with higher difficulty
            for candidate in all_projects:
                if candidate["career_category"] == proj["career_category"] and candidate["id"] != p_id:
                    next_proj_title = candidate["title"]
                    break

            reason = f"Fits your career track in {proj['career_category']}. "
            if p_diff == student_level:
                reason += f"Matches your estimated {student_level} difficulty profile."
            else:
                reason += f"Scaled to {p_diff} level (Your level is {student_level})."

            if not is_ready:
                reason += f" Currently missing prerequisite topics: {', '.join(missing)}."

            payload = {
                "project_id": p_id,
                "title": proj["title"],
                "description": proj["description"],
                "difficulty": p_diff,
                "estimated_duration_hours": proj["estimated_duration_hours"],
                "required_skills": self.repository.get_project_skills(p_id),
                "prerequisite_topics": [t.strip() for t in proj["prerequisite_topics"].split(",") if t.strip()] if proj["prerequisite_topics"] else [],
                "learning_outcomes": proj["learning_outcomes"],
                "career_category": proj["career_category"],
                "technology_stack": proj["technology_stack"],
                "dataset_name": None,
                "github_template_url": None,
                "portfolio_value_score": proj["portfolio_value_score"],
                "confidence_score": confidence,
                "recommendation_reason": reason,
                "suggested_next_project": next_proj_title,
                "is_ready": is_ready,
                "missing_prereqs": missing
            }

            # Inject datasets & github templates
            ds = self.repository.get_dataset(p_id)
            if ds:
                payload["dataset_name"] = ds["dataset_name"]
            gt = self.repository.get_github_template(p_id)
            if gt:
                payload["github_template_url"] = gt["repo_url"]

            if is_ready:
                eligible.append(payload)
            else:
                blocked.append(payload)

        # Sort both lists by confidence_score descending
        eligible = sorted(eligible, key=lambda x: x["confidence_score"], reverse=True)
        blocked = sorted(blocked, key=lambda x: x["confidence_score"], reverse=True)

        # Combine, prioritizing eligible projects
        merged = eligible + blocked
        
        # Save recommendations to database
        for rec in merged[:5]:
            self.repository.save_recommended_project(
                student_id=student_id,
                project_id=rec["project_id"],
                confidence=rec["confidence_score"],
                reason=rec["recommendation_reason"]
            )

        return merged[:5]
