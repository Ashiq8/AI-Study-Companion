"""
Question Generator module using Groq LLM.
Generates 1st assessment MCQs (exactly 1 per topic) and 2nd targeted assessment MCQs (for weak topics).
"""

from typing import List, Dict, Any
from services.rag.retriever import get_combined_context
from services.ai.llm_utils import call_groq_json
from config import get_logger

logger = get_logger(__name__)

FIRST_QUESTION_SYSTEM_PROMPT = """
You are an AI assessment specialist and expert tutor.
You will receive a TOPIC name and relevant DOCUMENT CONTEXT.
Your task is to generate EXACTLY ONE Multiple-Choice Question (MCQ) for the specified topic based on the context.

STRICT JSON SCHEMA REQUIRED:
{
  "topic": "Topic Name",
  "question": "Clear, objective multiple choice question text",
  "options": {
    "A": "Option A text",
    "B": "Option B text",
    "C": "Option C text",
    "D": "Option D text"
  },
  "correct_answer": "A",
  "difficulty_level": "Medium"
}

RULES:
1. Generate exactly 1 question for the topic.
2. Provide 4 distinct options (A, B, C, D).
3. Specify correct_answer as exactly one letter: "A", "B", "C", or "D".
4. Set difficulty_level to "Easy", "Medium", or "Hard".
5. Ensure the question tests understanding of the core concept in the topic context.
"""

SECOND_QUESTION_SYSTEM_PROMPT = """
You are an adaptive AI tutor.
A student struggled with a topic during their initial test and studied personalized notes.
Your task is to generate EXACTLY ONE NEW, targeted Multiple-Choice Question (MCQ) to test if they now understand the topic.

STRICT JSON SCHEMA REQUIRED:
{
  "topic": "Weak Topic Name",
  "question": "New targeted multiple choice question text",
  "options": {
    "A": "Option A text",
    "B": "Option B text",
    "C": "Option C text",
    "D": "Option D text"
  },
  "correct_answer": "A",
  "difficulty_level": "Easy-Medium"
}

RULES:
1. Make this question DIFFERENT from previous tests.
2. Focus on practical understanding of the study notes provided.
3. Keep the question supportive, encouraging, and slightly easier to build mastery.
"""


def generate_first_assessment(topics: List[str], session_id: str) -> List[Dict[str, Any]]:
    """
    Generates exactly ONE MCQ for EACH extracted topic in the document.

    Args:
        topics (List[str]): List of extracted major topics.
        session_id (str): Unique session identifier for context retrieval.

    Returns:
        List[Dict[str, Any]]: List of question objects, one per topic.
    """
    logger.info(f"Generating 1st assessment questions for {len(topics)} topics in session {session_id}.")
    questions: List[Dict[str, Any]] = []

    for index, topic in enumerate(topics):
        context = get_combined_context(session_id, topic=topic, top_k=3)
        user_prompt = (
            f"Topic: {topic}\n"
            f"Document Context:\n{context if context else 'General context for ' + topic}\n\n"
            f"Generate 1 MCQ for this topic."
        )

        try:
            q_data = call_groq_json(FIRST_QUESTION_SYSTEM_PROMPT, user_prompt, temperature=0.3)
            # Guarantee structure fields
            q_obj = {
                "question_id": f"q1_{index + 1}",
                "topic": topic,
                "question": q_data.get("question", f"What is the key principle of {topic}?"),
                "options": q_data.get("options", {
                    "A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"
                }),
                "correct_answer": str(q_data.get("correct_answer", "A")).upper().strip(),
                "difficulty_level": q_data.get("difficulty_level", "Medium")
            }
            questions.append(q_obj)
            logger.info(f"Generated question for topic: '{topic}'")
        except Exception as e:
            logger.error(f"Error generating question for topic '{topic}': {str(e)}", exc_info=True)
            # Provide fallback question object if call fails
            questions.append({
                "question_id": f"q1_{index + 1}",
                "topic": topic,
                "question": f"Which statement best describes {topic}?",
                "options": {
                    "A": f"Core concept of {topic}",
                    "B": f"Unrelated concept",
                    "C": f"Incorrect definition",
                    "D": f"Opposite of {topic}"
                },
                "correct_answer": "A",
                "difficulty_level": "Medium"
            })

    return questions


def generate_second_assessment(
    weak_topics: List[str],
    personalized_notes: Dict[str, Any],
    session_id: str
) -> List[Dict[str, Any]]:
    """
    Generates ONE NEW question for EACH weak topic based on personalized study notes.

    Args:
        weak_topics (List[str]): List of identified weak topics.
        personalized_notes (Dict[str, Any]): Dictionary of study notes per topic.
        session_id (str): Unique session identifier.

    Returns:
        List[Dict[str, Any]]: List of second assessment question objects.
    """
    logger.info(f"Generating 2nd assessment for {len(weak_topics)} weak topics.")
    questions: List[Dict[str, Any]] = []

    for index, topic in enumerate(weak_topics):
        notes_data = personalized_notes.get(topic, {})
        notes_str = str(notes_data) if isinstance(notes_data, dict) else str(notes_data)

        user_prompt = (
            f"Weak Topic: {topic}\n"
            f"Personalized Study Notes:\n{notes_str}\n\n"
            f"Generate a new targeted MCQ testing understanding of these study notes."
        )

        try:
            q_data = call_groq_json(SECOND_QUESTION_SYSTEM_PROMPT, user_prompt, temperature=0.3)
            q_obj = {
                "question_id": f"q2_{index + 1}",
                "topic": topic,
                "question": q_data.get("question", f"Based on your notes, what is crucial about {topic}?"),
                "options": q_data.get("options", {
                    "A": "Primary correct principle",
                    "B": "Common mistake option",
                    "C": "Incorrect assertion",
                    "D": "Irrelevant detail"
                }),
                "correct_answer": str(q_data.get("correct_answer", "A")).upper().strip(),
                "difficulty_level": q_data.get("difficulty_level", "Easy-Medium")
            }
            questions.append(q_obj)
        except Exception as e:
            logger.error(f"Error generating 2nd question for weak topic '{topic}': {str(e)}", exc_info=True)
            questions.append({
                "question_id": f"q2_{index + 1}",
                "topic": topic,
                "question": f"Which key takeaway from the notes applies to {topic}?",
                "options": {
                    "A": f"The fundamental rule of {topic}",
                    "B": f"A common misconception",
                    "C": f"An unverified assumption",
                    "D": f"None of the above"
                },
                "correct_answer": "A",
                "difficulty_level": "Easy-Medium"
            })

    return questions
