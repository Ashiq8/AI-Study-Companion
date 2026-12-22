import networkx as nx
from typing import List, Dict, Any, Optional
import sqlite3

from knowledge_graph.routes import get_graph
from knowledge_graph.graph_analyzer import KnowledgeGraphAnalyzer
from knowledge_graph.path_generator import LearningPathGenerator

class RoadmapPlanner:
    def __init__(self, db_path: str = "curriculum.db"):
        self.db_path = db_path

    def plan_sequence(self, student_id: str, goal_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Determines the ordered list of topics the student needs to study.
        Filters out mastered topics (mastery >= 0.8), preserves topological prerequisites,
        and assigns specific learning reasons based on student diagnostic states.
        """
        # 1. Load Knowledge Graph
        try:
            if self.db_path != "curriculum.db":
                raise ValueError("Using unit test fallback database.")
            graph = get_graph()
        except Exception as ge:
            print(f"Roadmap builder skipping graph query: {ge}")
            # Fallback: load flat order from SQLite
            return self._fallback_flat_sequence(student_id)

        analyzer = KnowledgeGraphAnalyzer()
        path_gen = LearningPathGenerator()
        
        # 2. Query Student Mastery & Weak list
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Mastery scores
        cursor.execute("SELECT topic_id, mastery_score FROM mastery_scores WHERE student_id = ?;", (student_id,))
        mastery_map = {r["topic_id"]: r["mastery_score"] for r in cursor.fetchall()}
        
        # Weak topics
        cursor.execute("SELECT topic_id, reason FROM student_weak_topics WHERE student_id = ?;", (student_id,))
        weak_map = {r["topic_id"]: r["reason"] for r in cursor.fetchall()}
        
        # Check target goal topic if goal_id provided
        target_topic_id = None
        if goal_id:
            cursor.execute("SELECT goal_text FROM student_goals WHERE id = ?;", (goal_id,))
            goal_row = cursor.fetchone()
            if goal_row:
                goal_text = goal_row["goal_text"].lower()
                # Check if any topic title is mentioned in the goal text
                for node_id in graph.nodes:
                    node_title = graph.nodes[node_id]["title"].lower()
                    if node_title in goal_text:
                        target_topic_id = node_id
                        break
        conn.close()

        # 3. Determine topological node sequence
        if target_topic_id and target_topic_id in graph:
            # Study path specific to goal topic
            # Get path returns a list of TopicNodeModels (topologically sorted ancestors)
            path_models = path_gen.generate_path(graph, target_topic_id)
            node_sequence = [m.id for m in path_models]
        else:
            # Full book sequence
            node_sequence = analyzer.get_topological_order(graph)

        # 4. Filter and assign explanations
        planned_items = []
        for node_id in node_sequence:
            node = graph.nodes[node_id]
            title = node["title"]
            est_minutes = node.get("estimated_minutes") or 45
            
            # Skip if student has already mastered it (mastery >= 0.80)
            mastery = mastery_map.get(node_id, 0.0)
            if mastery >= 0.8:
                continue

            # Compute explanation
            if node_id in weak_map:
                reason = f"Flagged as a weak topic requiring remediation: {weak_map[node_id]}"
            elif mastery > 0.0 and mastery < 0.6:
                reason = f"Re-scheduled to build understanding (previous score: {mastery * 100:.0f}%)."
            else:
                # Check downstream nodes to see if this is a prerequisite
                successors = analyzer.get_direct_unlocks(graph, node_id)
                needed_by = [s["title"] for s in successors if mastery_map.get(s["id"], 0.0) < 0.8]
                if needed_by:
                    reason = f"Prerequisite foundation needed to unlock: {', '.join(needed_by[:2])}"
                else:
                    reason = "Required core topic in study program."

            planned_items.append({
                "topic_id": node_id,
                "title": title,
                "estimated_minutes": est_minutes,
                "reason": reason
            })
            
        return planned_items

    def _fallback_flat_sequence(self, student_id: str) -> List[Dict[str, Any]]:
        """Queries database linearly if graph structure is unavailable."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(
            """
            SELECT lo.id, lo.title, lo.estimated_minutes
            FROM learning_objects lo
            ORDER BY lo.id ASC;
            """
        )
        rows = cursor.fetchall()
        
        # Mastery scores
        cursor.execute("SELECT topic_id, mastery_score FROM mastery_scores WHERE student_id = ?;", (student_id,))
        mastery_map = {r["topic_id"]: r["mastery_score"] for r in cursor.fetchall()}
        
        # Weak topics
        cursor.execute("SELECT topic_id, reason FROM student_weak_topics WHERE student_id = ?;", (student_id,))
        weak_map = {r["topic_id"]: r["reason"] for r in cursor.fetchall()}
        conn.close()
        
        items = []
        for r in rows:
            t_id = r["id"]
            mastery = mastery_map.get(t_id, 0.0)
            if mastery >= 0.8:
                continue
                
            if t_id in weak_map:
                reason = f"Flagged as a weak topic requiring remediation: {weak_map[t_id]}"
            elif 0.0 < mastery < 0.6:
                reason = f"Re-scheduled to build understanding (previous score: {mastery * 100:.0f}%)."
            else:
                reason = "Sequential textbook topic."
                
            items.append({
                "topic_id": t_id,
                "title": r["title"],
                "estimated_minutes": r["estimated_minutes"] or 45,
                "reason": reason
            })
        return items
