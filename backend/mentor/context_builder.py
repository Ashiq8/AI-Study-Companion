import sqlite3
from typing import Dict, Any, Optional

class MentorContextBuilder:
    def __init__(self, db_path: str = "curriculum.db"):
        self.db_path = db_path

    def build_context(self, student_id: str, topic_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Gathers profile, roadmap status, topic metadata, and mastery scores into a structured context dict.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        context = {
            "student_name": "Student",
            "preferred_style": "Reading",
            "daily_study_hours": 1.0,
            "mastery_level": 0.0,
            "weak_topics": [],
            "current_topic": {},
            "unlocked_next_steps": []
        }

        try:
            # 1. Fetch Student Profile
            cursor.execute("SELECT name, preferred_learning_style, daily_study_hours FROM students WHERE id = ?;", (student_id,))
            student = cursor.fetchone()
            if student:
                context["student_name"] = student["name"]
                context["preferred_style"] = student["preferred_learning_style"] or "Reading"
                context["daily_study_hours"] = student["daily_study_hours"] or 1.0

            # 2. Fetch Student Mastery & Weak list
            cursor.execute("SELECT topic_id, mastery_score FROM mastery_scores WHERE student_id = ?;", (student_id,))
            mastery_rows = cursor.fetchall()
            mastery_map = {m["topic_id"]: m["mastery_score"] for m in mastery_rows}
            
            cursor.execute(
                """
                SELECT wt.topic_id, lo.title 
                FROM student_weak_topics wt 
                JOIN learning_objects lo ON wt.topic_id = lo.id 
                WHERE wt.student_id = ?;
                """,
                (student_id,)
            )
            context["weak_topics"] = [r["title"] for r in cursor.fetchall()]

            # 3. Current Topic Details
            if topic_id:
                cursor.execute(
                    """
                    SELECT title, concept, skill, outcome, recommended_project, teaching_analogy 
                    FROM learning_objects 
                    WHERE id = ?;
                    """,
                    (topic_id,)
                )
                lo = cursor.fetchone()
                if lo:
                    # Gather objectives
                    cursor.execute("SELECT objective FROM lo_objectives WHERE lo_id = ?;", (topic_id,))
                    objectives = [r["objective"] for r in cursor.fetchall()]
                    
                    # Gather common mistakes
                    cursor.execute("SELECT mistake FROM lo_common_mistakes WHERE lo_id = ?;", (topic_id,))
                    mistakes = [r["mistake"] for r in cursor.fetchall()]

                    context["current_topic"] = {
                        "id": topic_id,
                        "title": lo["title"],
                        "concept": lo["concept"],
                        "skill": lo["skill"],
                        "outcome": lo["outcome"],
                        "recommended_project": lo["recommended_project"],
                        "teaching_analogy": lo["teaching_analogy"],
                        "objectives": objectives,
                        "common_mistakes": mistakes,
                        "student_mastery": mastery_map.get(topic_id, 0.0)
                    }

            # 4. Fetch Roadmap Next Steps
            cursor.execute(
                """
                SELECT lm.id 
                FROM learning_roadmaps lm 
                WHERE lm.student_id = ? AND lm.status = 'Active' 
                LIMIT 1;
                """,
                (student_id,)
            )
            rm_row = cursor.fetchone()
            if rm_row:
                cursor.execute(
                    """
                    SELECT lo.title, ri.target_date 
                    FROM roadmap_items ri 
                    JOIN learning_objects lo ON ri.topic_id = lo.id 
                    WHERE ri.roadmap_id = ? AND ri.status != 'Completed' 
                    ORDER BY ri.sequence_number ASC LIMIT 3;
                    """,
                    (rm_row["id"],)
                )
                context["unlocked_next_steps"] = [f"'{r['title']}' on {r['target_date']}" for r in cursor.fetchall()]

        except Exception as e:
            print(f"Context builder database query failed: {e}")
        finally:
            conn.close()

        return context
        
    def format_context_for_prompt(self, context: Dict[str, Any]) -> str:
        """Formats the context dict into a prompt instruction snippet."""
        ct = context["current_topic"]
        ct_str = "None"
        if ct:
            ct_str = f"""
- Topic: "{ct.get('title')}"
- Core Concept: {ct.get('concept')}
- Required Skill to build: {ct.get('skill')}
- Intended Outcome: {ct.get('outcome')}
- Recommended Coding Lab: {ct.get('recommended_project')}
- Real-World Analogy: {ct.get('teaching_analogy')}
- Learning Objectives: {ct.get('objectives')}
- Common Student Mistakes: {ct.get('common_mistakes')}
- Current Student Mastery Score: {ct.get('student_mastery') * 100:.1f}%
"""

        return f"""
=== STUDENT LEARNING CONTEXT ===
- Student Name: {context['student_name']}
- Preferred Learning Format: {context['preferred_style']}
- Daily Study Budget Target: {context['daily_study_hours']} hours/day
- Current Active Weak Topics (require reinforcement): {context['weak_topics']}
- Upcoming Study Schedule Milestones: {context['unlocked_next_steps']}
- Current Study Target Details: {ct_str}
================================
"""
