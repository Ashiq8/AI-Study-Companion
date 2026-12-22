import sqlite3
import datetime
from typing import List, Dict, Any, Optional

from revision.repository import RevisionRepository
from mentor.quiz_engine import QuizEngine
from mentor.explanation_engine import ExplanationEngine
from mentor.teaching_engine import TeachingEngine

class RevisionGenerator:
    def __init__(self, db_path: str = "curriculum.db"):
        self.db_path = db_path
        self.repository = RevisionRepository(db_path)
        self.quiz_engine = QuizEngine(self.repository)
        self.explain_engine = ExplanationEngine(self.repository)

    def generate_review_schedule(self, student_id: str):
        """
        Discovers topics from completed objectives, weak topics, or roadmap progress,
        and initializes them in the revision schedule.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Find candidate topic IDs
        topics = set()
        try:
            # 1. From completed learning objects
            cursor.execute("SELECT lo_id FROM student_completed_los WHERE student_id = ?;", (student_id,))
            for r in cursor.fetchall():
                topics.add(r["lo_id"])

            # 2. From weak topics list
            cursor.execute("SELECT topic_id FROM student_weak_topics WHERE student_id = ?;", (student_id,))
            for r in cursor.fetchall():
                topics.add(r["topic_id"])

            # 3. From active roadmap items that are completed or unlocked
            cursor.execute(
                """
                SELECT ri.topic_id 
                FROM roadmap_items ri
                JOIN learning_roadmaps lr ON ri.roadmap_id = lr.id
                WHERE lr.student_id = ? AND ri.status IN ('Completed', 'Unlocked');
                """,
                (student_id,)
            )
            for r in cursor.fetchall():
                topics.add(r["topic_id"])
        except sqlite3.OperationalError as oe:
            print(f"Skipping complete query in generator: {oe}")
            # Fallback mock topics for testing
            cursor.execute("SELECT id FROM learning_objects LIMIT 3;")
            for r in cursor.fetchall():
                topics.add(r["id"])

        conn.close()

        # Initialize schedules if not already existing
        today_str = datetime.date.today().strftime("%Y-%m-%d")
        for t_id in topics:
            schedule = self.repository.get_schedule(student_id, t_id)
            if not schedule:
                # Default SM-2 initialization
                self.repository.create_or_update_schedule(
                    student_id=student_id,
                    topic_id=t_id,
                    ef=2.5,
                    interval=1,
                    reps=0,
                    last_date=None,
                    next_date=today_str
                )

    def get_today_queue(self, student_id: str) -> List[Dict[str, Any]]:
        """
        Fetches the due spaced repetition items and adapts content based on topic mastery.
        """
        today_str = datetime.date.today().strftime("%Y-%m-%d")
        due_items = self.repository.get_due_schedules(student_id, today_str)

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Get student mastery maps
        cursor.execute("SELECT topic_id, mastery_score FROM mastery_scores WHERE student_id = ?;", (student_id,))
        mastery_rows = cursor.fetchall()
        mastery_map = {m["topic_id"]: m["mastery_score"] for m in mastery_rows}
        conn.close()

        queue = []
        for item in due_items:
            t_id = item["topic_id"]
            mastery = mastery_map.get(t_id, 0.0)

            # Determine adaptation difficulty
            if mastery >= 0.8:
                difficulty = "Quick Quiz"
                # Call QuizEngine for MCQ/short question
                practice = self.quiz_engine.generate_practice_question(student_id, t_id)
                content = {
                    "overview": f"Review target: {item['topic_title']}. Your mastery is high! Test your recall."
                }
            elif mastery >= 0.5:
                difficulty = "Conceptual Review"
                # Call ExplanationEngine for analogies + example
                explanation = self.explain_engine.generate_topic_explanation(student_id, t_id)
                practice = {
                    "question_text": explanation.practice_question,
                    "question_type": "MCQ" if "mcq" in item.get("recommended_style", "").lower() else "Conceptual",
                    "choices": None,
                    "correct_answer": "Review explanation details."
                }
                content = {
                    "explanation": explanation.explanation,
                    "analogy": explanation.analogy,
                    "example": explanation.example
                }
            else:
                difficulty = "Mini Lesson"
                # Call ExplanationEngine for full detailed explanation + analogies + projects + common mistakes
                explanation = self.explain_engine.generate_topic_explanation(student_id, t_id)
                practice = {
                    "question_text": explanation.practice_question,
                    "question_type": "Conceptual",
                    "choices": None,
                    "correct_answer": "Complete review task."
                }
                content = {
                    "lesson_explanation": explanation.explanation,
                    "analogy": explanation.analogy,
                    "example": explanation.example,
                    "coding_project_prompt": f"Practice with project idea: {explanation.suggested_next_step}"
                }

            queue.append({
                "topic_id": t_id,
                "topic_title": item["topic_title"],
                "difficulty_adapted": difficulty,
                "review_content": content,
                "practice_question": practice,
                "ease_factor": item["ease_factor"],
                "interval": item["interval"],
                "repetitions": item["repetitions"]
            })

        return queue
