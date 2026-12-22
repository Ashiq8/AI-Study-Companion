import sqlite3
from typing import Optional

class RoadmapRecommender:
    def __init__(self, db_path: str = "curriculum.db"):
        self.db_path = db_path

    def recommend_style(self, topic_id: str, preferred_style: str) -> str:
        """
        Assigns customized study materials and actions matching the student's preferred style.
        Extracts real-world analogies, code projects, or quiz blueprints from SQLite to populate recommendations.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(
            """
            SELECT title, concept, recommended_project, teaching_analogy 
            FROM learning_objects 
            WHERE id = ?;
            """, 
            (topic_id,)
        )
        lo = cursor.fetchone()
        conn.close()

        if not lo:
            return f"Review learning materials for: {preferred_style} study."

        title = lo["title"]
        concept = lo["concept"] or "Core Topic"
        project = lo["recommended_project"]
        analogy = lo["teaching_analogy"]
        
        style_clean = preferred_style.lower()

        if "hands-on" in style_clean or "practical" in style_clean:
            if project and project != "None":
                return f"Hands-on Lab: Build Project '{project}' to apply '{title}' concepts."
            else:
                return f"Coding Exercise: Write code demonstrating '{concept}'."
                
        elif "visual" in style_clean:
            if analogy:
                return f"Visual Study: Diagram the analogy: '{analogy}'."
            else:
                return f"Visual Review: Study structural figures representing '{concept}'."
                
        elif "mcq" in style_clean or "quiz" in style_clean:
            return f"Practice Drill: Complete MCQ assessments and Mastery criteria checks for '{title}'."
            
        else:
            # Default Reading
            if analogy:
                return f"Conceptual Reading: Read explanation of '{concept}'. Analogy: '{analogy}'."
            else:
                return f"Standard Study: Read text content, focusing on '{concept}' and associated examples."
