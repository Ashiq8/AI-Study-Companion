"""
Configuration module for the AI Adaptive Learning System.
Loads environment variables and sets up global application paths and settings.
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base project directory
BASE_DIR = Path(__file__).resolve().parent

# LLM provider settings
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()

# Groq API settings
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# Ollama settings
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3:latest")

# Embedding model name
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")

# Directories
DATABASE_DIR = BASE_DIR / os.getenv("DATABASE_DIR", "database")
UPLOADS_DIR = BASE_DIR / os.getenv("UPLOADS_DIR", "uploads")
VECTOR_DB_DIR = BASE_DIR / os.getenv("VECTOR_DB_DIR", "vector_db")

# Progress file path
PROGRESS_FILE = DATABASE_DIR / "progress.json"

# Ensure required directories exist
for directory in [DATABASE_DIR, UPLOADS_DIR, VECTOR_DB_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Host and Port settings
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

# Configure system logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)

def get_logger(name: str) -> logging.Logger:
    """Returns a configured logger instance for the given module name."""
    return logging.getLogger(name)
