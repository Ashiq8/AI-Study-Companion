from project_recommender.repository import ProjectRecommenderRepository
from project_recommender.project_matcher import ProjectMatcher
from project_recommender.dataset_recommender import DatasetRecommender
from project_recommender.github_recommender import GithubRecommender
from project_recommender.learning_path_generator import LearningPathGenerator
from project_recommender.analytics import ProjectAnalytics
from project_recommender.routes import router as project_router

__all__ = [
    "ProjectRecommenderRepository",
    "ProjectMatcher",
    "DatasetRecommender",
    "GithubRecommender",
    "LearningPathGenerator",
    "ProjectAnalytics",
    "project_router"
]
