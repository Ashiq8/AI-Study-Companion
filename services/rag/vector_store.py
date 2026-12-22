"""
Vector Store module using FAISS.
Manages creating, persisting, loading, and querying vector indices for document chunks.
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Tuple
import faiss
import numpy as np
from config import VECTOR_DB_DIR, get_logger

logger = get_logger(__name__)


def get_store_paths(session_id: str) -> Tuple[Path, Path]:
    """Returns the FAISS index path and metadata file path for a session ID."""
    session_dir = VECTOR_DB_DIR / session_id
    session_dir.mkdir(parents=True, exist_ok=True)
    index_path = session_dir / "index.faiss"
    meta_path = session_dir / "metadata.json"
    return index_path, meta_path


def create_and_save_vector_store(
    session_id: str,
    chunks: List[Dict[str, Any]],
    embeddings: np.ndarray
) -> bool:
    """
    Creates a FAISS index from embeddings, attaches chunk metadata, and persists to disk.

    Args:
        session_id (str): Unique session identifier.
        chunks (List[Dict[str, Any]]): List of chunk dictionaries containing text and chunk_id.
        embeddings (np.ndarray): 2D float32 numpy array of embeddings (normalized for cosine/IP).

    Returns:
        bool: True if successful.
    """
    logger.info(f"Creating FAISS vector index for session {session_id} with {len(chunks)} chunks.")
    if len(chunks) == 0 or embeddings.size == 0:
        logger.warning(f"Empty chunks/embeddings passed for session {session_id}.")
        return False

    try:
        dimension = embeddings.shape[1]
        # Use IndexFlatIP for cosine similarity with normalized vectors
        index = faiss.IndexFlatIP(dimension)
        index.add(embeddings)

        index_path, meta_path = get_store_paths(session_id)

        # Save FAISS index
        faiss.write_index(index, str(index_path))

        # Save Metadata JSON
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(chunks, f, indent=2, ensure_ascii=False)

        logger.info(f"FAISS index and metadata successfully saved to {index_path.parent}.")
        return True
    except Exception as e:
        logger.error(f"Failed to create FAISS vector store for {session_id}: {str(e)}", exc_info=True)
        raise RuntimeError(f"Vector store creation failed: {str(e)}") from e


def search_vector_store(
    session_id: str,
    query_embedding: np.ndarray,
    top_k: int = 3
) -> List[Dict[str, Any]]:
    """
    Queries the FAISS index for the given session to retrieve the top_k most relevant chunks.

    Args:
        session_id (str): Unique session identifier.
        query_embedding (np.ndarray): 1D or 2D embedding array of the search query.
        top_k (int): Number of top matches to return. Default 3.

    Returns:
        List[Dict[str, Any]]: List of matching chunk dictionaries with 'score'.
    """
    index_path, meta_path = get_store_paths(session_id)

    if not index_path.exists() or not meta_path.exists():
        logger.error(f"Vector store files not found for session_id: {session_id}")
        raise FileNotFoundError(f"No vector database found for session '{session_id}'.")

    try:
        index = faiss.read_index(str(index_path))
        with open(meta_path, "r", encoding="utf-8") as f:
            chunks: List[Dict[str, Any]] = json.load(f)

        # Ensure 2D query embedding
        if len(query_embedding.shape) == 1:
            query_embedding = np.expand_dims(query_embedding, axis=0)
        query_embedding = query_embedding.astype(np.float32)

        actual_k = min(top_k, index.ntotal)
        if actual_k == 0:
            return []

        scores, indices = index.search(query_embedding, actual_k)

        results: List[Dict[str, Any]] = []
        for score, idx in zip(scores[0], indices[0]):
            if 0 <= idx < len(chunks):
                match = dict(chunks[idx])
                match["score"] = float(score)
                results.append(match)

        return results
    except Exception as e:
        logger.error(f"Error querying vector store for {session_id}: {str(e)}", exc_info=True)
        raise RuntimeError(f"Vector store search failed: {str(e)}") from e
