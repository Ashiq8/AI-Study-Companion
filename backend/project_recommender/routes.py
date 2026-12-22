from fastapi import APIRouter, HTTPException
from typing import List, Optional
import datetime

from project_recommender.models import (
    RecommendRequest, ProjectResponseModel, CompleteProjectRequest,
    DatasetRecommendationResponse, GithubTemplateResponse,
    LearningPathResponse, LearningPathNode, ProjectAnalyticsResponse
)
from project_recommender.repository import ProjectRecommenderRepository
from project_recommender.project_matcher import ProjectMatcher
from project_recommender.dataset_recommender import DatasetRecommender
from project_recommender.github_recommender import GithubRecommender
from project_recommender.learning_path_generator import LearningPathGenerator
from project_recommender.analytics import ProjectAnalytics
from student.repository import StudentRepository

router = APIRouter(prefix="/projects", tags=["Intelligent Project Recommendation Engine"])

def get_services():
    db_path = "curriculum.db"
    repo = ProjectRecommenderRepository(db_path)
    student_repo = StudentRepository(db_path)
    matcher = ProjectMatcher(repo)
    dataset_rec = DatasetRecommender(repo)
    github_rec = GithubRecommender(repo)
    path_gen = LearningPathGenerator(repo)
    analytics_engine = ProjectAnalytics(repo)
    return repo, student_repo, matcher, dataset_rec, github_rec, path_gen, analytics_engine

@router.post("/recommend", response_model=List[ProjectResponseModel])
async def recommend_projects(request: RecommendRequest):
    """Generates ranked and prerequisite-filtered projects for the student."""
    repo, student_repo, matcher, _, _, _, _ = get_services()
    
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        ranked = matcher.get_ranked_recommendations(request.student_id)
        
        # Log in history
        for r in ranked:
            repo.save_history(request.student_id, r["project_id"], "Recommend")
            
        return [
            ProjectResponseModel(
                project_id=r["project_id"],
                title=r["title"],
                description=r["description"],
                difficulty=r["difficulty"],
                estimated_duration_hours=r["estimated_duration_hours"],
                required_skills=r["required_skills"],
                prerequisite_topics=r["prerequisite_topics"],
                learning_outcomes=r["learning_outcomes"],
                career_category=r["career_category"],
                technology_stack=r["technology_stack"],
                dataset_name=r["dataset_name"],
                github_template_url=r["github_template_url"],
                portfolio_value_score=r["portfolio_value_score"],
                confidence_score=r["confidence_score"],
                recommendation_reason=r["recommendation_reason"],
                suggested_next_project=r["suggested_next_project"]
            )
            for r in ranked
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate recommendations: {str(e)}")

@router.post("/complete")
async def complete_project(request: CompleteProjectRequest):
    """Marks a project as completed, logs history, and updates student skill mastery."""
    repo, student_repo, _, _, _, _, _ = get_services()
    
    student = student_repo.get_student(request.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    project = repo.get_project(request.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
        
    try:
        # 1. Log completion in db
        repo.save_completed_project(
            student_id=request.student_id,
            project_id=request.project_id,
            github_url=request.github_submission_url,
            score=request.student_score
        )
        
        # Update recommended status to Completed
        # Query active recommendation
        active_recs = repo.get_active_recommendations(request.student_id)
        for r in active_recs:
            if r["project_id"] == request.project_id:
                repo.save_recommended_project(
                    student_id=request.student_id,
                    project_id=request.project_id,
                    confidence=r["confidence_score"],
                    reason=r["recommendation_reason"]
                )
                # Update status of recommended project
                conn = repo._get_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE recommended_projects SET status = 'Completed' WHERE student_id = ? AND project_id = ?;",
                    (request.student_id, request.project_id)
                )
                conn.commit()
                conn.close()
                break

        # 2. Log history
        repo.save_history(request.student_id, request.project_id, "Complete")
        
        # 3. Dynamic Integration: update student topic mastery based on project skills!
        # If student gets a high grade (>= 7.0), we update their mastery in prerequisite topics!
        if request.student_score >= 7.0:
            skills = repo.get_project_skills(request.project_id)
            conn = repo._get_connection()
            cursor = conn.cursor()
            for sk in skills:
                # Find learning objects matching this skill
                cursor.execute("SELECT id FROM learning_objects WHERE skill LIKE ?;", (f"%{sk}%",))
                lo_ids = [row["id"] for row in cursor.fetchall()]
                for lo_id in lo_ids:
                    # Update mastery score to high confidence (e.g. 0.85)
                    cursor.execute(
                        """
                        INSERT INTO mastery_scores (student_id, topic_id, mastery_score, updated_at)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(student_id, topic_id) DO UPDATE SET
                            mastery_score = excluded.mastery_score,
                            updated_at = excluded.updated_at;
                        """,
                        (request.student_id, lo_id, 0.85, datetime.date.today().strftime("%Y-%m-%d"))
                    )
            conn.commit()
            conn.close()

        return {"message": "Project marked completed. Topic mastery scores boosted."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to record completion: {str(e)}")

@router.get("/history/{student_id}", response_model=List[ProjectResponseModel])
async def get_project_history(student_id: str):
    """Retrieves all past completed projects for the student."""
    repo, student_repo, _, _, _, _, _ = get_services()
    
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        completed = repo.get_completed_projects(student_id)
        res = []
        for c in completed:
            proj = repo.get_project(c["project_id"])
            res.append(
                ProjectResponseModel(
                    project_id=c["project_id"],
                    title=c["title"],
                    description=proj["description"] if proj else "No description",
                    difficulty=c["difficulty"],
                    estimated_duration_hours=proj["estimated_duration_hours"] if proj else 0,
                    required_skills=repo.get_project_skills(c["project_id"]),
                    prerequisite_topics=[t.strip() for t in proj["prerequisite_topics"].split(",") if t.strip()] if proj and proj["prerequisite_topics"] else [],
                    learning_outcomes=proj["learning_outcomes"] if proj else "None",
                    career_category=c["career_category"],
                    technology_stack=c["technology_stack"],
                    dataset_name=None,
                    github_template_url=c["github_submission_url"],
                    portfolio_value_score=proj["portfolio_value_score"] if proj else 5.0,
                    confidence_score=c["student_score"] / 10.0,
                    recommendation_reason="Completed project.",
                    suggested_next_project=None
                )
            )
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch project history: {str(e)}")

@router.get("/dataset/{project_id}", response_model=DatasetRecommendationResponse)
async def get_project_dataset(project_id: str):
    """Retrieves mapped dataset recommendations for the selected project."""
    _, _, _, dataset_rec, _, _, _ = get_services()
    
    try:
        ds = dataset_rec.get_dataset_for_project(project_id)
        if not ds:
            raise HTTPException(status_code=404, detail="No recommended dataset found for this project.")
        return DatasetRecommendationResponse(
            project_id=ds["project_id"],
            dataset_name=ds["dataset_name"],
            dataset_url_or_desc=ds["dataset_url_or_desc"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/github/{project_id}", response_model=GithubTemplateResponse)
async def get_project_github(project_id: str):
    """Retrieves starter GitHub repositories and folder templates."""
    _, _, _, _, github_rec, _, _ = get_services()
    
    try:
        gt = github_rec.get_template_for_project(project_id)
        if not gt:
            raise HTTPException(status_code=404, detail="No GitHub template found for this project.")
        return GithubTemplateResponse(
            project_id=gt["project_id"],
            repo_url=gt["repo_url"],
            folder_structure=gt["folder_structure"],
            readme_template=gt["readme_template"],
            deployment_template=gt["deployment_template"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/learning-path/{student_id}", response_model=LearningPathResponse)
async def get_learning_path(student_id: str):
    """Generates the sequenced career path of projects."""
    _, student_repo, _, _, _, path_gen, _ = get_services()
    
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        path = path_gen.generate_path(student_id)
        return LearningPathResponse(
            student_id=student_id,
            path=[
                LearningPathNode(
                    sequence_number=p["sequence_number"],
                    project_id=p["project_id"],
                    title=p["title"],
                    difficulty=p["difficulty"],
                    status=p["status"]
                )
                for p in path
            ]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compile learning path: {str(e)}")

@router.get("/analytics/{student_id}", response_model=ProjectAnalyticsResponse)
async def get_project_analytics(student_id: str):
    """Compiles portfolio metrics, coverage rates, and readiness statistics."""
    _, student_repo, _, _, _, _, analytics_engine = get_services()
    
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        stats = analytics_engine.get_statistics(student_id)
        return ProjectAnalyticsResponse(
            student_id=student_id,
            projects_completed=stats["projects_completed"],
            average_difficulty=stats["average_difficulty"],
            career_readiness_score=stats["career_readiness_score"],
            portfolio_score=stats["portfolio_score"],
            skill_coverage_pct=stats["skill_coverage_pct"],
            missing_skills=stats["missing_skills"],
            recommendation_confidence=stats["recommendation_confidence"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate project analytics: {str(e)}")

@router.get("/{student_id}", response_model=List[ProjectResponseModel])
async def get_active_recommendations(student_id: str):
    """Retrieves already calculated active recommendations for the student (GET /projects/{student_id})."""
    repo, student_repo, _, _, _, _, _ = get_services()
    
    student = student_repo.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found.")
        
    try:
        active = repo.get_active_recommendations(student_id)
        return [
            ProjectResponseModel(
                project_id=r["project_id"],
                title=r["title"],
                description=r["description"],
                difficulty=r["difficulty"],
                estimated_duration_hours=r["estimated_duration_hours"],
                required_skills=repo.get_project_skills(r["project_id"]),
                prerequisite_topics=[t.strip() for t in r["prerequisite_topics"].split(",") if t.strip()] if r["prerequisite_topics"] else [],
                learning_outcomes=r["learning_outcomes"],
                career_category=r["career_category"],
                technology_stack=r["technology_stack"],
                dataset_name=None,
                github_template_url=None,
                portfolio_value_score=r["portfolio_value_score"],
                confidence_score=r["confidence_score"],
                recommendation_reason=r["recommendation_reason"],
                suggested_next_project=None
            )
            for r in active
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load active recommendations: {str(e)}")
