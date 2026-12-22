"""
Topic Extractor module using Groq LLM.
Extracts major educational/conceptual topics from raw document text while filtering out meta-content.
"""

import re
from collections import Counter
from typing import List
from services.ai.llm_utils import call_groq_json
from config import get_logger

logger = get_logger(__name__)

SYSTEM_PROMPT = """
You are an expert curriculum designer and AI academic analyzer.
Your task is to analyze document text and extract ONLY the major core topics and sub-concepts discussed in the material.

STRICT RULES:
1. Extract only core educational/technical topics (e.g., "Linear Regression", "Gradient Descent", "Neural Networks").
2. DO NOT include meta-content such as:
   - Table of contents
   - Index pages
   - Reference lists or citations
   - Page numbers, headers, or footers
   - Author names, affiliations, copyright statements
3. Extract between 3 to 10 distinct, meaningful major topics based on document length and scope.
4. Output strictly valid JSON matching this schema:
   {
     "topics": [
       "Topic Name 1",
       "Topic Name 2"
     ]
   }
"""

STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "into", "about", "than",
    "then", "they", "their", "there", "these", "those", "have", "will", "been",
    "more", "such", "which", "using", "while", "through", "over", "under", "between",
    "after", "before", "because", "without", "within", "during", "where", "when",
    "your", "ours", "other", "study", "document", "text", "material", "content"
}


def _fallback_topics(document_text: str) -> List[str]:
    """Heuristic fallback for topic extraction when the external LLM is unavailable."""
    cleaned_text = re.sub(r"[^A-Za-z0-9\s-]", " ", document_text)
    words = [word.lower() for word in cleaned_text.split() if len(word) > 3]
    filtered_words = [word for word in words if word not in STOPWORDS]

    if not filtered_words:
        return ["General Overview"]

    counts = Counter(filtered_words)
    top_terms = [term for term, _ in counts.most_common(5)]
    topic_labels = [term.replace("-", " ").title() for term in top_terms]

    if len(topic_labels) >= 3:
        return topic_labels[:3]
    return topic_labels + ["General Overview"]


def extract_topics(document_text: str) -> List[str]:
    """
    Calls Groq LLM to extract major conceptual topics from document text.

    Args:
        document_text (str): Full text of the document.

    Returns:
        List[str]: List of extracted major topic titles.
    """
    logger.info("Extracting major topics from document text.")

    # Truncate input text if excessively long to avoid token limit errors
    max_sample_chars = 15000
    sample_text = document_text[:max_sample_chars]
    if len(document_text) > max_sample_chars:
        sample_text += "\n\n...[document text truncated for topic extraction]..."

    user_prompt = f"Extract all major topics from the following text:\n\n{sample_text}"

    try:
        data = call_groq_json(SYSTEM_PROMPT, user_prompt, temperature=0.1)
        topics = data.get("topics", [])
        if not isinstance(topics, list) or len(topics) == 0:
            logger.warning("No topics returned in Groq response. Falling back to default list.")
            return ["General Overview"]

        # Clean string whitespace
        cleaned_topics = [str(t).strip() for t in topics if str(t).strip()]
        logger.info(f"Extracted {len(cleaned_topics)} topics: {cleaned_topics}")
        return cleaned_topics
    except Exception as e:
        logger.warning(f"Groq topic extraction unavailable; using heuristic fallback: {str(e)}")
        fallback_topics = _fallback_topics(sample_text)
        logger.info(f"Fallback topics generated: {fallback_topics}")
        return fallback_topics
