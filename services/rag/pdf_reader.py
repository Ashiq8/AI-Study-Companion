"""
PDF Reader module using PyMuPDF (fitz).
Extracts text content from uploaded PDF documents.
"""

from typing import List, Dict, Any
import fitz  # PyMuPDF
from config import get_logger

logger = get_logger(__name__)


def extract_text_from_pdf(file_path: str) -> Dict[str, Any]:
    """
    Extracts text from a PDF file page by page.

    Args:
        file_path (str): Absolute path to the PDF file.

    Returns:
        Dict[str, Any]: Dictionary containing full_text, page_texts list, and total_pages.
    """
    logger.info(f"Extracting text from PDF: {file_path}")
    try:
        doc = fitz.open(file_path)
        page_texts: List[Dict[str, Any]] = []
        full_text_list: List[str] = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text").strip()
            if text:
                page_texts.append({
                    "page": page_num + 1,
                    "text": text
                })
                full_text_list.append(text)

        full_text = "\n\n".join(full_text_list)
        total_pages = len(doc)
        doc.close()

        logger.info(f"Successfully extracted {len(full_text_list)} pages out of {total_pages} total pages.")
        return {
            "full_text": full_text,
            "pages": page_texts,
            "total_pages": total_pages
        }
    except Exception as e:
        logger.error(f"Error reading PDF file {file_path}: {str(e)}", exc_info=True)
        raise RuntimeError(f"Failed to read PDF file: {str(e)}") from e
