from typing import List, Dict, Any
from project_recommender.repository import ProjectRecommenderRepository

class LearningPathGenerator:
    def __init__(self, repository: ProjectRecommenderRepository):
        self.repository = repository

    def generate_path(self, student_id: str) -> List[Dict[str, Any]]:
        """
        Sequences completed and active projects chronologically based on difficulty
        to map out a learning progression path.
        """
        completed = {p["project_id"]: p for p in self.repository.get_completed_projects(student_id)}
        active = {p["project_id"]: p for p in self.repository.get_active_recommendations(student_id)}
        all_projects = self.repository.get_projects()

        # Sort projects by difficulty weight
        diff_weights = {"Beginner": 1, "Intermediate": 2, "Advanced": 3, "Expert": 4}
        sorted_projects = sorted(all_projects, key=lambda x: diff_weights.get(x["difficulty"], 1))

        path = []
        for i, proj in enumerate(sorted_projects):
            p_id = proj["id"]
            
            # Determine status
            if p_id in completed:
                status = "Completed"
            elif p_id in active:
                status = "Unlocked"
            else:
                status = "Locked"

            path.append({
                "sequence_number": i + 1,
                "project_id": p_id,
                "title": proj["title"],
                "difficulty": proj["difficulty"],
                "status": status
            })

        return path
