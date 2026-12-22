from typing import Optional, Dict, Any
from project_recommender.repository import ProjectRecommenderRepository

class DatasetRecommender:
    def __init__(self, repository: ProjectRecommenderRepository):
        self.repository = repository

    def get_dataset_for_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves mapped dataset requirements for the selected project."""
        ds = self.repository.get_dataset(project_id)
        if ds:
            return {
                "project_id": project_id,
                "dataset_name": ds["dataset_name"],
                "dataset_url_or_desc": ds["dataset_url_or_desc"]
            }
        return None
