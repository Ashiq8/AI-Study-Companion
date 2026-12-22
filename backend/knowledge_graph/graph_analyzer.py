import networkx as nx
from typing import List, Dict, Tuple, Set, Any

class KnowledgeGraphAnalyzer:
    def check_cycles(self, graph: nx.DiGraph) -> Tuple[bool, List[List[str]]]:
        """
        Checks if the graph contains any cycles.
        Returns:
            (is_acyclic, list_of_cycles)
            is_acyclic: True if no cycles exist, False otherwise.
            list_of_cycles: List of cycles, where each cycle is a list of node IDs.
        """
        cycles = list(nx.simple_cycles(graph))
        is_acyclic = len(cycles) == 0
        return is_acyclic, cycles

    def get_topological_order(self, graph: nx.DiGraph) -> List[str]:
        """
        Returns a topological sorting of node IDs if the graph is acyclic.
        Raises nx.NetworkXUnfeasible if a cycle exists.
        """
        return list(nx.topological_sort(graph))

    def get_direct_prerequisites(self, graph: nx.DiGraph, topic_id: str) -> List[Dict[str, str]]:
        """Returns direct incoming prerequisite nodes as [{'id': id, 'title': title}]."""
        if topic_id not in graph:
            return []
        preds = graph.predecessors(topic_id)
        return [{"id": p_id, "title": graph.nodes[p_id]["title"]} for p_id in preds]

    def get_direct_unlocks(self, graph: nx.DiGraph, topic_id: str) -> List[Dict[str, str]]:
        """Returns direct outgoing unlocked nodes as [{'id': id, 'title': title}]."""
        if topic_id not in graph:
            return []
        succs = graph.successors(topic_id)
        return [{"id": s_id, "title": graph.nodes[s_id]["title"]} for s_id in succs]

    def get_transitive_prerequisites(self, graph: nx.DiGraph, topic_id: str) -> List[Dict[str, str]]:
        """
        Returns all recursive prerequisites (ancestors) sorted topologically,
        ensuring a valid sequential learning order.
        """
        if topic_id not in graph:
            return []
        
        ancestors = nx.ancestors(graph, topic_id)
        if not ancestors:
            return []
            
        # Get topological sort of the entire graph and filter for ancestors
        # This keeps the ancestor elements in valid chronological order
        full_topo = list(nx.topological_sort(graph))
        sorted_ancestors = [node for node in full_topo if node in ancestors]
        
        return [{"id": node, "title": graph.nodes[node]["title"]} for node in sorted_ancestors]

    def get_transitive_unlocks(self, graph: nx.DiGraph, topic_id: str) -> List[Dict[str, str]]:
        """
        Returns all recursive unlocks (descendants) sorted topologically.
        """
        if topic_id not in graph:
            return []
            
        descendants = nx.descendants(graph, topic_id)
        if not descendants:
            return []
            
        full_topo = list(nx.topological_sort(graph))
        sorted_descendants = [node for node in full_topo if node in descendants]
        
        return [{"id": node, "title": graph.nodes[node]["title"]} for node in sorted_descendants]
