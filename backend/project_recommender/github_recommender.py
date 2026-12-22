from typing import Optional, Dict, Any
from project_recommender.repository import ProjectRecommenderRepository

class GithubRecommender:
    def __init__(self, repository: ProjectRecommenderRepository):
        self.repository = repository

    def get_template_for_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves folder structures, READMEs, and deployment blueprints for a project."""
        gt = self.repository.get_github_template(project_id)
        if gt:
            return {
                "project_id": project_id,
                "repo_url": gt["repo_url"],
                "folder_structure": gt["folder_structure"],
                "readme_template": gt["readme_template"],
                "deployment_template": gt["deployment_template"]
            }
        return None
