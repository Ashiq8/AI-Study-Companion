"""
Upload route handling PDF file uploads, RAG pipeline processing, topic extraction, and 1st assessment pre-generation.
"""

import uuid
import shutil
from datetime import datetime, timezone
from fastapi import APIRouter, UploadFile, File, HTTPException
from config import UPLOADS_DIR, get_logger
from services.rag.pdf_reader import extract_text_from_pdf
from services.rag.chunker import chunk_text
from services.rag.embedding import generate_embeddings
from services.rag.vector_store import create_and_save_vector_store
from services.ai.topic_extractor import extract_topics
from services.ai.question_generator import generate_first_assessment
from database.progress_db import save_session_record

logger = get_logger(__name__)
router = APIRouter(prefix="/api", tags=["PDF Upload & Indexing"])


@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    """
    Uploads a PDF, processes text extraction, chunking, embeddings, FAISS storage, topic extraction, and initial quiz generation.
    """
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    session_id = str(uuid.uuid4())
    saved_file_path = UPLOADS_DIR / f"{session_id}_{file.filename}"

    try:
        # Save file to uploads directory
        with open(saved_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info(f"Saved uploaded PDF to {saved_file_path}")

        # Step 1 & 2: Read PDF and extract text
        pdf_data = extract_text_from_pdf(str(saved_file_path))
        full_text = pdf_data.get("full_text", "")
        if not full_text:
            raise HTTPException(status_code=400, detail="Uploaded PDF contains no extractable text.")

        # Step 3: Chunk text
        chunks = chunk_text(full_text, chunk_size=800, chunk_overlap=150)

        # Step 4: Generate embeddings
        chunk_texts = [c["text"] for c in chunks]
        embeddings = generate_embeddings(chunk_texts)

        # Step 5: Store in FAISS
        create_and_save_vector_store(session_id, chunks, embeddings)

        # Step 6: Extract topics
        topics = extract_topics(full_text)

        # Step 7: Generate ONE MCQ per topic
        first_questions = generate_first_assessment(topics, session_id)

        # Step 17 (Initial record creation): Save session progress
        session_record = {
            "session_id": session_id,
            "filename": file.filename,
            "upload_time": datetime.now(timezone.utc).isoformat(),
            "extracted_topics": topics,
            "first_assessment": {
                "questions": first_questions,
                "status": "pending"
            },
            "weak_topics": [],
            "personalized_notes": {},
            "second_assessment": {
                "questions": [],
                "status": "pending"
            },
            "final_score": None,
            "improvement_percentage": None
        }
        save_session_record(session_record)

        return {
            "status": "success",
            "message": "PDF uploaded and processed successfully.",
            "session_id": session_id,
            "filename": file.filename,
            "total_pages": pdf_data.get("total_pages", 0),
            "total_chunks": len(chunks),
            "topics": topics,
            "first_assessment_questions": first_questions
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during PDF processing workflow for {file.filename}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {str(e)}") from e
