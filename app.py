"""
Main FastAPI Application Entry Point.
Integrates all service routers and exposes RESTful API endpoints for the AI Adaptive Learning System.
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from config import get_logger, HOST, PORT
from routes import upload, assessment, submit, tutor, progress

logger = get_logger("app")

# Initialize FastAPI application
app = FastAPI(
    title="Adaptive AI Learning System using RAG and Ollama",
    description="Production-Ready AI Adaptive Learning Engine with FAISS, PyMuPDF, SentenceTransformers, and local Ollama llama3",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(upload.router)
app.include_router(assessment.router)
app.include_router(submit.router)
app.include_router(tutor.router)
app.include_router(progress.router)


@app.get("/")
async def root():
    """Healthcheck endpoint returning system status."""
    return {
        "system": "Adaptive AI Learning System using RAG and Ollama",
        "status": "online",
        "docs": f"http://{HOST}:{PORT}/docs"
    }


if __name__ == "__main__":
    import uvicorn
    reload_enabled = os.getenv("UVICORN_RELOAD", "0").lower() in {"1", "true", "yes"}
    logger.info(f"Starting server on {HOST}:{PORT} (reload={reload_enabled})...")
    uvicorn.run("app:app", host=HOST, port=PORT, reload=reload_enabled)
