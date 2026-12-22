from fastapi import APIRouter, HTTPException, UploadFile, File, BackgroundTasks
from pydantic import BaseModel
import shutil
import os
from curriculum.extractor import CurriculumExtractor
from curriculum.models import CurriculumModel

router = APIRouter(prefix="/curriculum", tags=["Curriculum"])
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

class ExtractRequest(BaseModel):
    filename: str

@router.post("/extract", response_model=CurriculumModel)
async def extract_from_filename(request: ExtractRequest):
    """
    Extracts the complete Course Knowledge Model from a PDF already uploaded in the uploads folder.
    """
    pdf_path = os.path.join(UPLOAD_FOLDER, request.filename)
    if not os.path.exists(pdf_path):
        raise HTTPException(
            status_code=404, 
            detail=f"File {request.filename} not found in uploads folder."
        )
    
    try:
        extractor = CurriculumExtractor()
        curriculum = extractor.extract_curriculum(pdf_path)
        return curriculum
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Extraction failed: {str(e)}"
        )

@router.post("/extract/file", response_model=CurriculumModel)
async def extract_from_uploaded_file(file: UploadFile = File(...)):
    """
    Uploads a new PDF file and extracts the complete Course Knowledge Model in a single request.
    """
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    file_path = os.path.join(UPLOAD_FOLDER, file.filename)
    
    # Save the file temporarily
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {str(e)}")
        
    try:
        extractor = CurriculumExtractor()
        curriculum = extractor.extract_curriculum(file_path)
        return curriculum
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Extraction failed: {str(e)}"
        )
