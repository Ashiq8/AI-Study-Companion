"""
Rewriter module using Groq LLM.
Synthesizes simple, adaptive personalized study notes for weak topics using RAG retrieved chunks.
"""

from typing import List, Dict, Any
from services.rag.retriever import get_combined_context
from services.ai.llm_utils import call_groq_json
from config import get_logger

logger = get_logger(__name__)

REWRITER_SYSTEM_PROMPT = """
You are a master academic tutor specializing in adaptive learning.
Your task is to rewrite complex educational concepts into clear, simple, and memorable study notes.

You MUST structure your response as JSON matching the exact schema below:

{
  "topic": "Topic Name",
  "explanation": "Clear, simplified explanation of the core concept...",
  "real_life_example": "Relatable real-world analogy or practical scenario...",
  "important_points": [
    "Key bullet point 1",
    "Key bullet point 2",
    "Key bullet point 3"
  ],
  "common_mistakes": [
    "Common misconception or error 1",
    "Pitfall to avoid 2"
  ],
  "summary": "Brief 1-2 sentence recap..."
}

STRICT INSTRUCTIONS:
1. Explain the topic in simple, intuitive language suitable for a student struggling with the concept.
2. Provide a concrete, vivid real-life example.
3. Highlight critical takeaways and common pitfalls.
4. Output strictly valid JSON.
"""


def generate_personalized_notes(
    weak_topics: List[str],
    session_id: str
) -> Dict[str, Any]:
    """
    Generates personalized study notes for weak topics using retrieved context.

    Args:
        weak_topics (List[str]): List of weak topic names.
        session_id (str): Unique session identifier.

    Returns:
        Dict[str, Any]: Mapping of topic_name -> study notes JSON dictionary.
    """
    logger.info(f"Generating personalized study notes for {len(weak_topics)} weak topics.")
    notes_by_topic: Dict[str, Any] = {}

    for topic in weak_topics:
        context = get_combined_context(session_id, topic=topic, top_k=4)

        user_prompt = (
            f"Weak Topic: {topic}\n"
            f"Relevant Document Context:\n{context if context else 'General context for ' + topic}\n\n"
            f"Generate structured study notes explaining this topic clearly."
        )

        try:
            notes_data = call_groq_json(REWRITER_SYSTEM_PROMPT, user_prompt, temperature=0.3)
            # Ensure proper schema fields
            notes_by_topic[topic] = {
                "topic": topic,
                "explanation": notes_data.get("explanation", f"Simplified explanation of {topic}."),
                "real_life_example": notes_data.get("real_life_example", f"Practical scenario illustrating {topic}."),
                "important_points": notes_data.get("important_points", [f"Key aspect of {topic}"]),
                "common_mistakes": notes_data.get("common_mistakes", [f"Misunderstanding {topic}"]),
                "summary": notes_data.get("summary", f"Summary of {topic}.")
            }
            logger.info(f"Successfully generated study notes for weak topic: '{topic}'")
        except Exception as e:
            logger.error(f"Error generating study notes for topic '{topic}': {str(e)}", exc_info=True)
            # Provide fallback notes structure
            notes_by_topic[topic] = {
                "topic": topic,
                "explanation": f"Personalized review notes for {topic}.",
                "real_life_example": f"Imagine applying {topic} in everyday decision making.",
                "important_points": [f"Understand the fundamentals of {topic}."],
                "common_mistakes": ["Confusing key terms with related subjects."],
                "summary": f"Review {topic} fundamentals before retaking the assessment."
            }

    return notes_by_topic
