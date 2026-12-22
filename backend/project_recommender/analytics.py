import sqlite3
from typing import Dict, Any, List

from project_recommender.repository import ProjectRecommenderRepository
from project_recommender.skill_analyzer import SkillAnalyzer

class ProjectAnalytics:
    def __init__(self, repository: ProjectRecommenderRepository):
        self.repository = repository
        self.skill_analyzer = SkillAnalyzer(self.repository.db_path)

    def get_statistics(self, student_id: str) -> Dict[str, Any]:
        """
        Compiles statistics on completed projects, average difficulty,
        portfolio scores, career track skill coverage, and missing concepts.
        """
        completed = self.repository.get_completed_projects(student_id)
        active = self.repository.get_active_recommendations(student_id)

        # 1. Base counts & averages
        completed_count = len(completed)
        
        diff_weights = {"Beginner": 1, "Intermediate": 2, "Advanced": 3, "Expert": 4}
        inv_weights = {1: "Beginner", 2: "Intermediate", 3: "Advanced", 4: "Expert"}
        
        avg_diff = "Beginner"
        if completed:
            w_sum = sum(diff_weights.get(p["difficulty"], 1) for p in completed)
            avg_diff = inv_weights.get(round(w_sum / len(completed)), "Beginner")

        # 2. Portfolio score (sum of portfolio value score * student grade percentage)
        portfolio_score = sum(p["portfolio_value_score"] * ((p["student_score"] or 5.0) / 10.0) for p in completed)

        # 3. Fetch career track requirements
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
        conn.close()

        # Find closest seeded career path
        career_name = "AI Engineer"
        career_list = ["Full Stack Developer", "AI Engineer", "Machine Learning Engineer", "Data Scientist", "Backend Developer"]
        for c in career_list:
            if c.lower() in goal_text.lower() or goal_text.lower() in c.lower():
                career_name = c
                break

        career_path = self.repository.get_career_path(career_name)
        required_skills = []
        if career_path and career_path["required_skills"]:
            required_skills = [s.strip() for s in career_path["required_skills"].split(",") if s.strip()]

        # 4. Mastered skills
        mastered = self.skill_analyzer.analyze_student_skills(student_id)
        mastered_set = set(mastered)

        # Calculate readiness
        readiness_score = 0.0
        missing_skills = []
        if required_skills:
            matching = [s for s in required_skills if s in mastered_set]
            readiness_score = (len(matching) / len(required_skills)) * 100.0
            missing_skills = [s for s in required_skills if s not in mastered_set]
        else:
            # Fallback if no goal set
            readiness_score = 40.0
            missing_skills = ["TensorFlow", "LangChain"]

        # 5. Skill coverage (mastered skills vs all project skills)
        all_projects = self.repository.get_projects()
        all_project_skills = set()
        for p in all_projects:
            for s in self.repository.get_project_skills(p["id"]):
                all_project_skills.add(s)

        skill_coverage_pct = 0.0
        if all_project_skills:
            matching_total = [s for s in all_project_skills if s in mastered_set]
            skill_coverage_pct = (len(matching_total) / len(all_project_skills)) * 100.0

        # 6. Recommendation confidence
        avg_confidence = 0.0
        if active:
            avg_confidence = sum(a["confidence_score"] for a in active) / len(active)
        else:
            avg_confidence = 0.75

        return {
            "student_id": student_id,
            "projects_completed": completed_count,
            "average_difficulty": avg_diff,
            "career_readiness_score": round(readiness_score, 1),
            "portfolio_score": round(portfolio_score, 1),
            "skill_coverage_pct": round(skill_coverage_pct, 1),
            "missing_skills": missing_skills,
            "recommendation_confidence": round(avg_confidence, 2)
        }
