"""
Evaluator module for grading assessments.
Evaluates 1st assessment answers to determine strong/weak topics and evaluates 2nd assessment for improvement analytics.
"""

from typing import List, Dict, Any
from config import get_logger

logger = get_logger(__name__)


def evaluate_first_assessment(
    questions: List[Dict[str, Any]],
    user_answers: Dict[str, str]
) -> Dict[str, Any]:
    """
    Evaluates student answers for the 1st assessment.

    Args:
        questions (List[Dict[str, Any]]): List of first assessment question dicts.
        user_answers (Dict[str, str]): Mapping of question_id to selected answer ("A", "B", "C", or "D").

    Returns:
        Dict[str, Any]: Evaluation payload including score, percentage, correct/wrong lists, strong/weak topics, feedback.
    """
    total_questions = len(questions)
    correct_count = 0
    correct_answers_detail = []
    wrong_answers_detail = []
    strong_topics = []
    weak_topics = []

    for q in questions:
        q_id = q["question_id"]
        topic = q["topic"]
        correct_option = str(q.get("correct_answer", "")).upper().strip()
        user_option = str(user_answers.get(q_id, "")).upper().strip()

        is_correct = (user_option == correct_option)

        detail = {
            "question_id": q_id,
            "topic": topic,
            "question": q.get("question", ""),
            "user_answer": user_option,
            "correct_answer": correct_option,
            "is_correct": is_correct
        }

        if is_correct:
            correct_count += 1
            correct_answers_detail.append(detail)
            if topic not in strong_topics:
                strong_topics.append(topic)
        else:
            wrong_answers_detail.append(detail)
            if topic not in weak_topics:
                weak_topics.append(topic)

    # Ensure topics aren't duplicated between strong/weak if repeated
    strong_topics = [t for t in strong_topics if t not in weak_topics]

    percentage = round((correct_count / total_questions * 100), 2) if total_questions > 0 else 0.0

    # Generate constructive qualitative feedback string based on score percentage
    if percentage >= 80:
        feedback = "Outstanding performance! You have a solid grasp of the primary concepts."
    elif percentage >= 50:
        feedback = "Good effort! You showed strong understanding in several areas, but a few concepts require revision."
    else:
        feedback = "Targeted review needed. Focus on studying the personalized notes for your weak topics to build mastery."

    result = {
        "overall_score": f"{correct_count}/{total_questions}",
        "correct_count": correct_count,
        "total_questions": total_questions,
        "percentage": percentage,
        "correct_answers": correct_answers_detail,
        "wrong_answers": wrong_answers_detail,
        "strong_topics": strong_topics,
        "weak_topics": weak_topics,
        "feedback": feedback
    }

    logger.info(f"Evaluated 1st assessment: score {correct_count}/{total_questions} ({percentage}%), weak topics: {weak_topics}")
    return result


def evaluate_second_assessment(
    second_questions: List[Dict[str, Any]],
    second_user_answers: Dict[str, str],
    first_evaluation: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Evaluates student answers for the 2nd assessment and computes net improvement stats.

    Args:
        second_questions (List[Dict[str, Any]]): List of second assessment question dicts.
        second_user_answers (Dict[str, str]): Mapping of question_id to selected answer.
        first_evaluation (Dict[str, Any]): Evaluation payload from 1st assessment.

    Returns:
        Dict[str, Any]: Comprehensive improvement report.
    """
    first_correct = first_evaluation.get("correct_count", 0)
    first_total = first_evaluation.get("total_questions", 1)
    first_percentage = first_evaluation.get("percentage", 0.0)

    total_second = len(second_questions)
    second_correct = 0
    improved_topics = []
    still_weak_topics = []

    for q in second_questions:
        q_id = q["question_id"]
        topic = q["topic"]
        correct_option = str(q.get("correct_answer", "")).upper().strip()
        user_option = str(second_user_answers.get(q_id, "")).upper().strip()

        if user_option == correct_option:
            second_correct += 1
            if topic not in improved_topics:
                improved_topics.append(topic)
        else:
            if topic not in still_weak_topics:
                still_weak_topics.append(topic)

    second_percentage = round((second_correct / total_second * 100), 2) if total_second > 0 else 0.0

    # Calculate overall combined post-remediation score
    combined_correct = first_correct + second_correct
    combined_total = first_total + total_second
    final_combined_percentage = round((combined_correct / combined_total * 100), 2) if combined_total > 0 else 0.0

    improvement_percentage = round(final_combined_percentage - first_percentage, 2)

    # Generate tailored recommendations based on post-remediation outcome
    if len(still_weak_topics) == 0:
        recommendations = "Excellent progress! You have mastered all previously weak topics."
    else:
        recommendations = (
            f"Great progress! You improved in {len(improved_topics)} topics. "
            f"We recommend further review for: {', '.join(still_weak_topics)}."
        )

    report = {
        "first_score": f"{first_correct}/{first_total} ({first_percentage}%)",
        "second_score": f"{second_correct}/{total_second} ({second_percentage}%)",
        "final_combined_score": f"{combined_correct}/{combined_total} ({final_combined_percentage}%)",
        "improvement_percentage": improvement_percentage,
        "improved_topics": improved_topics,
        "still_weak_topics": still_weak_topics,
        "recommendations": recommendations
    }

    logger.info(f"Evaluated 2nd assessment: net improvement {improvement_percentage}%. Improved: {improved_topics}, Still weak: {still_weak_topics}")
    return report
