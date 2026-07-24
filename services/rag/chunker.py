"""
Text Chunker module using LangChain's RecursiveCharacterTextSplitter.
Splits raw document text into semantically cohesive chunks for embedding and vector search.
"""

from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config import get_logger

logger = get_logger(__name__)


def chunk_text(
    text: str,
    chunk_size: int = 800,
    chunk_overlap: int = 150
) -> List[Dict[str, Any]]:
    """
    Splits input text into overlapping chunks using RecursiveCharacterTextSplitter.

    Args:
        text (str): The raw document text to split.
        chunk_size (int): Max number of characters per chunk. Default 800.
        chunk_overlap (int): Overlap characters between adjacent chunks. Default 150.

    Returns:
        List[Dict[str, Any]]: List of chunk dicts with 'chunk_id', 'text', and 'char_length'.
    """
    logger.info(f"Chunking text of length {len(text)} chars (chunk_size={chunk_size}, overlap={chunk_overlap}).")
    if not text or not text.strip():
        logger.warning("Empty text passed to chunk_text.")
        return []

    try:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        raw_chunks = splitter.split_text(text)

        chunks: List[Dict[str, Any]] = []
        for index, chunk_content in enumerate(raw_chunks):
            cleaned_content = chunk_content.strip()
            if cleaned_content:
                chunks.append({
                    "chunk_id": index,
                    "text": cleaned_content,
                    "char_length": len(cleaned_content)
                })

        logger.info(f"Generated {len(chunks)} text chunks.")
        return chunks
    except Exception as e:
        logger.error(f"Error chunking text: {str(e)}", exc_info=True)
        raise RuntimeError(f"Text chunking failed: {str(e)}") from e
