import networkx as nx
from typing import List, Dict, Any, Optional
from assessment.repository import AssessmentRepository
from knowledge_graph.routes import get_graph
from knowledge_graph.graph_analyzer import KnowledgeGraphAnalyzer

class AdaptiveAssessmentEngine:
    def __init__(self, repository: Optional[AssessmentRepository] = None):
        self.repository = repository or AssessmentRepository()

    def recommend_next_assessment(self, student_id: str) -> Dict[str, Any]:
        """
        Recommends the next topic the student should be assessed on.
        Adaptive logic:
        1. If the student has "weak topics" (mastery < 0.60):
           - Look up their direct prerequisites in the graph.
           - Recommend assessing any un-mastered prerequisite topic first to isolate learning gaps.
        2. If all prerequisites of weak topics are mastered (or no weak topics exist):
           - Recommend assessing the next unlocked topic in topological order.
        3. Default fallback: Recommend the first introductory topic in the graph.
        """
        try:
            graph = get_graph()
        except Exception:
            return {
                "recommendation_type": "Introductory",
                "topic_id": None,
                "topic_title": "General Introduction",
                "reason": "Knowledge graph not initialized. Please upload a textbook PDF first."
            }

        analyzer = KnowledgeGraphAnalyzer()
        
        # Load mastery scores
        mastery_rows = self.repository.get_mastery_scores(student_id)
        mastery_map = {m["topic_id"]: m["mastery_score"] for m in mastery_rows}
        
        # 1. Look for weak topics
        weak_topics = [m_id for m_id, score in mastery_map.items() if score < 0.6]
        
        # If there are weak topics, check their prerequisites
        for weak_id in weak_topics:
            if weak_id not in graph:
                continue
                
            prereqs = analyzer.get_direct_prerequisites(graph, weak_id)
            for p in prereqs:
                p_id = p["id"]
                p_mastery = mastery_map.get(p_id, 0.0)
                # If a prerequisite is not mastered (mastery < 0.60), recommend assessing it first!
                if p_mastery < 0.6:
                    return {
                        "recommendation_type": "Isolate Gap (Prerequisite)",
                        "topic_id": p_id,
                        "topic_title": p["title"],
                        "reason": f"Prerequisite for weak topic '{graph.nodes[weak_id]['title']}' is not yet mastered."
                    }
                    
        # 2. If no weak topics need prerequisite gaps isolated, find next unlocked topic
        completed_ids = [m_id for m_id, score in mastery_map.items() if score >= 0.6]
        
        # Re-use Phase 2 next topic unlock algorithm
        from knowledge_graph.path_generator import LearningPathGenerator
        generator = LearningPathGenerator()
        unlocked = generator.get_next_topics(graph, completed_ids)
        
        if unlocked:
            # Recommend the first unlocked topic in topological order
            target = unlocked[0]
            return {
                "recommendation_type": "Next Topic in Sequence",
                "topic_id": target.id,
                "topic_title": target.title,
                "reason": "Prerequisites satisfied. Ready to test understanding of the next topic."
            }
            
        # 3. Default to the first node in topological order of the graph if nothing else maps
        try:
            topo = analyzer.get_topological_order(graph)
            if topo:
                first_node = topo[0]
                return {
                    "recommendation_type": "Introductory Diagnostic",
                    "topic_id": first_node,
                    "topic_title": graph.nodes[first_node]["title"],
                    "reason": "Initial introductory diagnostic assessment to establish baseline."
                }
        except Exception:
            pass
            
        return {
            "recommendation_type": "Complete",
            "topic_id": None,
            "topic_title": "Full Mastery Achieved",
            "reason": "All topics in the Knowledge Graph have been successfully assessed and mastered!"
        }
