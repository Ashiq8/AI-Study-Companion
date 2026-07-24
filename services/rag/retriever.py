"""
Retriever module combining embedding generation and FAISS vector database lookup.
Provides high-level retrieval methods for fetching relevant document chunks for topics or queries.
"""

from typing import List, Dict, Any
from services.rag.embedding import generate_single_embedding
from services.rag.vector_store import search_vector_store
from config import get_logger

logger = get_logger(__name__)


def retrieve_relevant_chunks(
    session_id: str,
    query: str,
    top_k: int = 3
) -> List[Dict[str, Any]]:
    """
    Generates embedding for query and searches vector store for matching chunks.

    Args:
        session_id (str): Unique session identifier.
        query (str): Concept topic or text query.
        top_k (int): Number of top matching chunks to retrieve. Default 3.

    Returns:
        List[Dict[str, Any]]: List of matching chunk dicts with text and score.
    """
    logger.info(f"Retrieving top {top_k} chunks for query '{query}' in session {session_id}.")
    try:
        query_vec = generate_single_embedding(query)
        matches = search_vector_store(session_id, query_vec, top_k=top_k)
        return matches
    except Exception as e:
        logger.error(f"Failed to retrieve chunks for query '{query}': {str(e)}", exc_info=True)
        return []


def get_combined_context(
    session_id: str,
    topic: str,
    top_k: int = 3
) -> str:
    """
    Retrieves and combines top_k relevant text chunks into a single formatted string context.

    Args:
        session_id (str): Unique session identifier.
        topic (str): Topic name to search context for.
        top_k (int): Number of top chunks to fetch.

    Returns:
        str: Combined context string for LLM prompting.
    """
    chunks = retrieve_relevant_chunks(session_id, query=topic, top_k=top_k)
    if not chunks:
        return ""
    combined_texts = [f"[Chunk {c.get('chunk_id', i+1)}]: {c.get('text', '')}" for i, c in enumerate(chunks)]
    return "\n\n".join(combined_texts)
