import sqlite3
import os
import datetime
import uuid
from typing import List, Dict, Any, Optional

class ProjectRecommenderRepository:
    def __init__(self, db_path: str = "curriculum.db"):
        self.db_path = db_path
        self._initialize_db()
        self._seed_data()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _initialize_db(self):
        statements = [
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                difficulty TEXT NOT NULL, -- Beginner, Intermediate, Advanced, Expert
                estimated_duration_hours INTEGER NOT NULL,
                learning_outcomes TEXT,
                career_category TEXT NOT NULL,
                technology_stack TEXT NOT NULL,
                portfolio_value_score REAL NOT NULL,
                prerequisite_topics TEXT
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS project_skills (
                project_id TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                PRIMARY KEY(project_id, skill_name),
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS datasets (
                project_id TEXT NOT NULL,
                dataset_name TEXT NOT NULL,
                dataset_url_or_desc TEXT,
                PRIMARY KEY(project_id, dataset_name),
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS github_templates (
                project_id TEXT NOT NULL PRIMARY KEY,
                repo_url TEXT NOT NULL,
                folder_structure TEXT,
                readme_template TEXT,
                deployment_template TEXT,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS completed_projects (
                student_id TEXT NOT NULL,
                project_id TEXT NOT NULL,
                completed_at TEXT NOT NULL,
                github_submission_url TEXT,
                student_score REAL,
                PRIMARY KEY(student_id, project_id),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS recommended_projects (
                student_id TEXT NOT NULL,
                project_id TEXT NOT NULL,
                recommended_at TEXT NOT NULL,
                confidence_score REAL NOT NULL,
                recommendation_reason TEXT,
                status TEXT NOT NULL, -- Active, Completed, Ignored
                PRIMARY KEY(student_id, project_id),
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS project_history (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                project_id TEXT NOT NULL,
                action TEXT NOT NULL, -- Recommend, Start, Complete
                timestamp TEXT NOT NULL,
                FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS career_paths (
                career_name TEXT PRIMARY KEY,
                required_skills TEXT NOT NULL -- Comma-separated list of skills
            );
            """
        ]
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            for stmt in statements:
                cursor.execute(stmt)
            conn.commit()
        except sqlite3.OperationalError as oe:
            print(f"Warning: Project tables init failed: {oe}")
        finally:
            conn.close()

    def _seed_data(self):
        """Seeds baseline projects, skills, datasets, and templates into SQLite."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Check if already seeded
        try:
            cursor.execute("SELECT COUNT(*) FROM projects;")
            if cursor.fetchone()[0] > 0:
                conn.close()
                return
        except sqlite3.OperationalError:
            conn.close()
            return
            
        try:
            # 1. Insert career paths
            career_seeds = [
                ("Full Stack Developer", "Python,FastAPI,SQL,Backend development,HTML,CSS,Javascript,Supabase"),
                ("AI Engineer", "Python,LLMs,LangChain,Vector Databases,RAG,Deep Learning,TensorFlow"),
                ("Machine Learning Engineer", "Python,NumPy,Pandas,Scikit-learn,CNNs,TensorFlow,Deep Learning"),
                ("Data Scientist", "Python,SQL,Pandas,NumPy,Data analysis,Data visualization"),
                ("Backend Developer", "Python,FastAPI,SQL,Backend development,Redis,Docker,PostgreSQL")
            ]
            cursor.executemany("INSERT OR IGNORE INTO career_paths (career_name, required_skills) VALUES (?, ?);", career_seeds)

            # 2. Insert projects
            projects = [
                ("proj_sales_db", "Sales Dashboard", "A data science visualization dashboard mapping business revenues.", "Beginner", 15, "Learn data aggregation and dashboards", "Data Scientist", "Python, SQL, Pandas", 7.0, "Project Overview"),
                ("proj_titanic_ml", "Titanic Survival Prediction", "An intermediate ML classifier predicting passenger survivability.", "Intermediate", 20, "Understand model evaluation and features", "Machine Learning Engineer", "Python, NumPy, Pandas, Scikit-learn", 8.0, "Problem Statement, Objectives"),
                ("proj_restaurant_ordering", "Restaurant Microservices Ordering System", "A backend scaling project for digital menu management.", "Advanced", 40, "Build microservices and Supabase backend bindings", "Full Stack Developer", "Python, FastAPI, Supabase", 9.0, "Technology Stack, Project Overview"),
                ("proj_tumor_seg", "Brain Tumor MRI Segmentation", "An advanced medical image segmentation CNN model.", "Advanced", 35, "Implement deep learning CNN architectures", "AI Engineer", "Python, TensorFlow, OpenCV", 9.2, "Matrices, Vectors"),
                ("proj_enterprise_tutor", "Enterprise AI Tutor Chatbot", "An expert RAG-based educational mentor supporting Socratic teaching.", "Expert", 60, "Deploy LangChain with Vector Databases", "AI Engineer", "Python, LLMs, LangChain, VectorDB", 9.8, "Technology Stack, Matrices, Vectors")
            ]
            cursor.executemany("INSERT INTO projects (id, title, description, difficulty, estimated_duration_hours, learning_outcomes, career_category, technology_stack, portfolio_value_score, prerequisite_topics) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);", projects)

            # 3. Insert project skills
            skills = [
                ("proj_sales_db", "SQL"), ("proj_sales_db", "Pandas"), ("proj_sales_db", "Data analysis"),
                ("proj_titanic_ml", "Python"), ("proj_titanic_ml", "NumPy"), ("proj_titanic_ml", "Pandas"), ("proj_titanic_ml", "Scikit-learn"),
                ("proj_restaurant_ordering", "FastAPI"), ("proj_restaurant_ordering", "SQL"), ("proj_restaurant_ordering", "Backend development"), ("proj_restaurant_ordering", "Supabase"),
                ("proj_tumor_seg", "TensorFlow"), ("proj_tumor_seg", "CNNs"), ("proj_tumor_seg", "Deep Learning"),
                ("proj_enterprise_tutor", "LLMs"), ("proj_enterprise_tutor", "LangChain"), ("proj_enterprise_tutor", "Vector Databases"), ("proj_enterprise_tutor", "RAG")
            ]
            cursor.executemany("INSERT INTO project_skills (project_id, skill_name) VALUES (?, ?);", skills)

            # 4. Insert datasets
            datasets = [
                ("proj_sales_db", "Housing Prices", "Kaggle real-estate sale prices dataset."),
                ("proj_titanic_ml", "Titanic Dataset", "Passenger details and survival statuses."),
                ("proj_tumor_seg", "Brain MRI", "Segmented medical scans from hospital repositories."),
                ("proj_enterprise_tutor", "Financial News", "Vector indexed financial textbooks and transcripts.")
            ]
            cursor.executemany("INSERT INTO datasets (project_id, dataset_name, dataset_url_or_desc) VALUES (?, ?, ?);", datasets)

            # 5. Insert github templates
            templates = [
                ("proj_sales_db", "https://github.com/starter/sales-dashboard", "src/components, data/raw", "README: How to run pandas", "Deploy: Streamlit Cloud"),
                ("proj_titanic_ml", "https://github.com/starter/titanic-ml", "notebooks/, src/models", "README: How to train models", "Deploy: Kaggle submission"),
                ("proj_restaurant_ordering", "https://github.com/starter/restaurant-microservice", "services/auth, services/orders", "README: Supabase setup guide", "Deploy: Supabase Edge functions"),
                ("proj_tumor_seg", "https://github.com/starter/tumor-seg", "models/, data/preprocessing", "README: GPU training setup", "Deploy: HuggingFace Spaces"),
                ("proj_enterprise_tutor", "https://github.com/starter/enterprise-ai-tutor", "api/, vectors/store", "README: Vector DB and LangChain config", "Deploy: Docker + AWS ECS")
            ]
            cursor.executemany("INSERT INTO github_templates (project_id, repo_url, folder_structure, readme_template, deployment_template) VALUES (?, ?, ?, ?, ?);", templates)

            conn.commit()
        except Exception as e:
            print(f"Error seeding project recommender data: {e}")
        finally:
            conn.close()

    def get_projects(self) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM projects;")
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM projects WHERE id = ?;", (project_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_project_skills(self, project_id: str) -> List[str]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT skill_name FROM project_skills WHERE project_id = ?;", (project_id,))
            return [r["skill_name"] for r in cursor.fetchall()]
        finally:
            conn.close()

    def get_completed_projects(self, student_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT cp.*, p.title, p.difficulty, p.career_category, p.technology_stack, p.portfolio_value_score
                FROM completed_projects cp
                JOIN projects p ON cp.project_id = p.id
                WHERE cp.student_id = ? ORDER BY cp.completed_at DESC;
                """,
                (student_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def save_completed_project(self, student_id: str, project_id: str, github_url: Optional[str], score: float):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.datetime.utcnow().isoformat()
            cursor.execute(
                """
                INSERT INTO completed_projects (student_id, project_id, completed_at, github_submission_url, student_score)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(student_id, project_id) DO UPDATE SET
                    completed_at = excluded.completed_at,
                    github_submission_url = excluded.github_submission_url,
                    student_score = excluded.student_score;
                """,
                (student_id, project_id, now_str, github_url, score)
            )
            conn.commit()
        finally:
            conn.close()

    def save_recommended_project(self, student_id: str, project_id: str, confidence: float, reason: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.datetime.utcnow().isoformat()
            cursor.execute(
                """
                INSERT INTO recommended_projects (student_id, project_id, recommended_at, confidence_score, recommendation_reason, status)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id, project_id) DO UPDATE SET
                    confidence_score = excluded.confidence_score,
                    recommendation_reason = excluded.recommendation_reason,
                    status = excluded.status;
                """,
                (student_id, project_id, now_str, confidence, reason, "Active")
            )
            conn.commit()
        finally:
            conn.close()

    def get_active_recommendations(self, student_id: str) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT rp.*, p.title, p.description, p.difficulty, p.estimated_duration_hours, p.learning_outcomes, p.career_category, p.technology_stack, p.portfolio_value_score
                FROM recommended_projects rp
                JOIN projects p ON rp.project_id = p.id
                WHERE rp.student_id = ? AND rp.status = 'Active'
                ORDER BY rp.confidence_score DESC;
                """,
                (student_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_dataset(self, project_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM datasets WHERE project_id = ?;", (project_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_github_template(self, project_id: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM github_templates WHERE project_id = ?;", (project_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def save_history(self, student_id: str, project_id: str, action: str):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            h_id = f"ph_{uuid.uuid4().hex[:8]}" if hasattr(uuid, "uuid4") else f"ph_{datetime.datetime.utcnow().timestamp()}"
            now_str = datetime.datetime.utcnow().isoformat()
            cursor.execute(
                """
                INSERT INTO project_history (id, student_id, project_id, action, timestamp)
                VALUES (?, ?, ?, ?, ?);
                """,
                (h_id, student_id, project_id, action, now_str)
            )
            conn.commit()
        finally:
            conn.close()

    def get_career_path(self, career_name: str) -> Optional[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM career_paths WHERE career_name = ?;", (career_name,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()
