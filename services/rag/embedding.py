"""
Embedding module using sentence-transformers (all-MiniLM-L6-v2).
Generates dense vector representations for text chunks and search queries.
"""

import os
from typing import List
import numpy as np

# Keep tokenizer parallelism off on Windows to avoid intermittent low-level runtime errors
# during batch embedding generation in the upload workflow.
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

from sentence_transformers import SentenceTransformer
from config import EMBEDDING_MODEL_NAME, get_logger

try:
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
except Exception:
    pass

logger = get_logger(__name__)

# Global singleton instance for the SentenceTransformer model
_model_instance: SentenceTransformer | None = None


def get_embedding_model() -> SentenceTransformer:
    """
    Returns the singleton SentenceTransformer model instance.
    Loads the model if not already cached in memory.
    """
    global _model_instance
    if _model_instance is None:
        logger.info(f"Loading SentenceTransformer model: {EMBEDDING_MODEL_NAME}")
        try:
            _model_instance = SentenceTransformer(EMBEDDING_MODEL_NAME)
            logger.info("SentenceTransformer model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load embedding model '{EMBEDDING_MODEL_NAME}': {str(e)}", exc_info=True)
            raise RuntimeError(f"Embedding model initialization failed: {str(e)}") from e
    return _model_instance


def generate_embeddings(texts: List[str]) -> np.ndarray:
    """
    Generates normalized dense vector embeddings for a list of text strings.

    Args:
        texts (List[str]): List of input text strings.

    Returns:
        np.ndarray: 2D float32 numpy array of shape (len(texts), embedding_dim).
    """
    if not texts:
        return np.empty((0, 384), dtype=np.float32)

    model = get_embedding_model()
    try:
        embeddings = model.encode(
            texts,
            batch_size=16,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
            device="cpu"
        )
        return embeddings.astype(np.float32)
    except Exception as e:
        logger.warning(f"Primary embedding attempt failed; retrying with reduced batch size: {str(e)}")
        try:
            embeddings = model.encode(
                texts,
                batch_size=1,
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=True,
                device="cpu"
            )
            return embeddings.astype(np.float32)
        except Exception as retry_error:
            logger.error(f"Error generating embeddings for {len(texts)} texts: {str(retry_error)}", exc_info=True)
            raise RuntimeError(f"Embedding generation failed: {str(retry_error)}") from retry_error


def generate_single_embedding(text: str) -> np.ndarray:
    """
    Generates normalized embedding vector for a single text query.

    Args:
        text (str): Input query text string.

    Returns:
        np.ndarray: 1D float32 numpy array of shape (embedding_dim,).
    """
    embeddings = generate_embeddings([text])
    return embeddings[0]
