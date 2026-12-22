import unittest
import networkx as nx
import sys
from typing import List, Dict, Any

# Reconfigure stdout to UTF-8 to prevent console encode crashes on Windows
sys.stdout.reconfigure(encoding='utf-8')

from knowledge_graph.graph_builder import KnowledgeGraphBuilder
from knowledge_graph.graph_analyzer import KnowledgeGraphAnalyzer
from knowledge_graph.path_generator import LearningPathGenerator

class MockRepository:
    def __init__(self, topics: List[Dict[str, Any]], prereqs: List[Dict[str, Any]]):
        self.topics = topics
        self.prereqs = prereqs

    def get_all_topics(self) -> List[Dict[str, Any]]:
        return self.topics

    def get_all_prerequisites(self) -> List[Dict[str, Any]]:
        return self.prereqs

    def get_all_unlocks(self) -> List[Dict[str, Any]]:
        return []

class TestKnowledgeGraph(unittest.TestCase):
    def setUp(self):
        # 1. Setup mock topics
        self.mock_topics = [
            {
                "id": "t1", "title": "Python Basics", "difficulty": "Beginner", 
                "cognitive_load": "Low", "estimated_minutes": 30, 
                "start_page": 1, "end_page": 5, "concept": "Programming", "skill": "Scripting"
            },
            {
                "id": "t2", "title": "Linear Algebra Basics", "difficulty": "Beginner", 
                "cognitive_load": "Medium", "estimated_minutes": 45, 
                "start_page": 6, "end_page": 10, "concept": "Math", "skill": "Matrices"
            },
            {
                "id": "t3", "title": "Linear Regression", "difficulty": "Intermediate", 
                "cognitive_load": "Medium", "estimated_minutes": 60, 
                "start_page": 11, "end_page": 15, "concept": "ML", "skill": "Fitting"
            },
            {
                "id": "t4", "title": "Neural Networks", "difficulty": "Advanced", 
                "cognitive_load": "High", "estimated_minutes": 90, 
                "start_page": 16, "end_page": 20, "concept": "Deep Learning", "skill": "Backpropagation"
            }
        ]
        
        # 2. Setup mock prerequisite links
        # t3 requires t1 and t2
        # t4 requires t3
        self.mock_prereqs = [
            {"lo_id": "t3", "prerequisite_topic_title": "Python Basics"},
            {"lo_id": "t3", "prerequisite_topic_title": "Linear Algebra Basics"},
            {"lo_id": "t4", "prerequisite_topic_title": "Linear Regression"},
            {"lo_id": "t4", "prerequisite_topic_title": "External Domain Prereq"} # External prereq test
        ]
        
        self.repo = MockRepository(self.mock_topics, self.mock_prereqs)
        self.builder = KnowledgeGraphBuilder(self.repo)
        self.graph = self.builder.build_graph()
        self.analyzer = KnowledgeGraphAnalyzer()
        self.generator = LearningPathGenerator()

    def test_graph_building(self):
        """Verify nodes and edges are parsed correctly, and external links are captured as properties."""
        # 4 topics, 4 nodes
        self.assertEqual(self.graph.number_of_nodes(), 4)
        # 3 internal edges
        self.assertEqual(self.graph.number_of_edges(), 3)
        
        # Check edge existence
        self.assertTrue(self.graph.has_edge("t1", "t3"))
        self.assertTrue(self.graph.has_edge("t2", "t3"))
        self.assertTrue(self.graph.has_edge("t3", "t4"))
        
        # Check external prerequisite assignment
        self.assertIn("External Domain Prereq", self.graph.nodes["t4"]["external_prerequisites"])

    def test_cycle_detection(self):
        """Verify cycle checker finds acyclic graphs and reports cycles when they are introduced."""
        is_acyclic, cycles = self.analyzer.check_cycles(self.graph)
        self.assertTrue(is_acyclic)
        self.assertEqual(len(cycles), 0)
        
        # Introduce cycle: t4 -> t1
        cyclic_graph = self.graph.copy()
        cyclic_graph.add_edge("t4", "t1")
        
        is_acyclic_cycle, cycles_list = self.analyzer.check_cycles(cyclic_graph)
        self.assertFalse(is_acyclic_cycle)
        self.assertEqual(len(cycles_list), 1)
        self.assertIn("t1", cycles_list[0])
        self.assertIn("t4", cycles_list[0])

    def test_topological_sorting(self):
        """Verify topological order returns nodes in chronological learning dependency order."""
        order = self.analyzer.get_topological_order(self.graph)
        # t1 and t2 should come before t3, and t3 before t4
        self.assertTrue(order.index("t1") < order.index("t3"))
        self.assertTrue(order.index("t2") < order.index("t3"))
        self.assertTrue(order.index("t3") < order.index("t4"))

    def test_prerequisite_lookups(self):
        """Verify direct and transitive prerequisite queries resolve correctly."""
        # t3 direct prereqs
        direct_t3 = self.analyzer.get_direct_prerequisites(self.graph, "t3")
        direct_ids = {item["id"] for item in direct_t3}
        self.assertEqual(direct_ids, {"t1", "t2"})
        
        # t4 transitive prereqs (recursive ancestors)
        transitive_t4 = self.analyzer.get_transitive_prerequisites(self.graph, "t4")
        transitive_ids = [item["id"] for item in transitive_t4]
        # Must be topologically sorted, so t3 is last in prerequisite list
        self.assertEqual(transitive_ids[-1], "t3")
        self.assertTrue("t1" in transitive_ids)
        self.assertTrue("t2" in transitive_ids)

    def test_unlock_lookups(self):
        """Verify direct and transitive unlock (descendant) lookups resolve correctly."""
        # t1 direct unlocks
        direct_unlocks_t1 = self.analyzer.get_direct_unlocks(self.graph, "t1")
        self.assertEqual(len(direct_unlocks_t1), 1)
        self.assertEqual(direct_unlocks_t1[0]["id"], "t3")
        
        # t1 transitive unlocks
        transitive_unlocks_t1 = self.analyzer.get_transitive_unlocks(self.graph, "t1")
        transitive_ids = {item["id"] for item in transitive_unlocks_t1}
        self.assertEqual(transitive_ids, {"t3", "t4"})

    def test_learning_path_generation(self):
        """Verify path generator collects target and all ancestors in topological order."""
        path = self.generator.generate_learning_path(self.graph, "t4")
        path_ids = [item.id for item in path]
        
        self.assertEqual(len(path_ids), 4)
        self.assertEqual(path_ids[-1], "t4")
        self.assertEqual(path_ids[-2], "t3")

    def test_next_topic_recommendation(self):
        """Verify next topics unlock only when all prerequisite dependencies are satisfied."""
        # 1. No topics completed: t1 and t2 should be suggested (have 0 prerequisites)
        next_empty = self.generator.get_next_topics(self.graph, [])
        next_empty_ids = {item.id for item in next_empty}
        self.assertEqual(next_empty_ids, {"t1", "t2"})
        
        # 2. Only t1 completed: t2 should be suggested (t3 requires both t1 and t2)
        next_t1 = self.generator.get_next_topics(self.graph, ["t1"])
        next_t1_ids = {item.id for item in next_t1}
        self.assertEqual(next_t1_ids, {"t2"})
        
        # 3. t1 and t2 completed: t3 is unlocked
        next_t1_t2 = self.generator.get_next_topics(self.graph, ["t1", "t2"])
        next_t1_t2_ids = {item.id for item in next_t1_t2}
        self.assertEqual(next_t1_t2_ids, {"t3"})

if __name__ == "__main__":
    unittest.main()
