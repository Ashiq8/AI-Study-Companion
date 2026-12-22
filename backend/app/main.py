from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes.upload import router as upload_router
from routes.curriculum import router as curriculum_router
from knowledge_graph import graph_router
from student import student_router
from assessment import assessment_router
from roadmap import roadmap_router
from mentor import mentor_router
from revision import revision_router
from interview import interview_router
from project_recommender import project_router

app = FastAPI(
    title="AI Study Companion",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router)
app.include_router(curriculum_router)
app.include_router(graph_router)
app.include_router(student_router)
app.include_router(assessment_router)
app.include_router(roadmap_router)
app.include_router(mentor_router)
app.include_router(revision_router)
app.include_router(interview_router)
app.include_router(project_router)

@app.get("/")
def home():
    return {
        "message": "AI Study Companion Backend Running 🚀"
    }
