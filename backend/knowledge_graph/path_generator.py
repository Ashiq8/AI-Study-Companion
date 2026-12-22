import networkx as nx
from typing import List, Set
from knowledge_graph.models import TopicNodeModel

class LearningPathGenerator:
    def generate_learning_path(self, graph: nx.DiGraph, target_topic_id: str) -> List[TopicNodeModel]:
        """
        Gathers all ancestors (transitive prerequisites) of the target topic,
        creates a subgraph, sorts it topologically, and outputs the study path.
        """
        if target_topic_id not in graph:
            return []

        # Find all prerequisites
        ancestors = nx.ancestors(graph, target_topic_id)
        
        # Include the target topic itself in the path
        path_nodes = list(ancestors) + [target_topic_id]
        
        # Subgraph containing only target topic and its ancestors
        subgraph = graph.subgraph(path_nodes)
        
        # Sort topologically
        try:
            sorted_nodes = list(nx.topological_sort(subgraph))
        except nx.NetworkXUnfeasible:
            # Fallback if cycles are somehow present
            sorted_nodes = path_nodes

        # Convert to model representations
        path = []
        for n_id in sorted_nodes:
            attrs = graph.nodes[n_id]
            path.append(
                TopicNodeModel(
                    id=n_id,
                    title=attrs["title"],
                    difficulty=attrs["difficulty"],
                    cognitive_load=attrs["cognitive_load"],
                    estimated_minutes=attrs["estimated_minutes"],
                    page_range=attrs["page_range"],
                    concept=attrs["concept"],
                    skill=attrs["skill"]
                )
            )
            
        return path

    def get_next_topics(self, graph: nx.DiGraph, completed_ids: List[str]) -> List[TopicNodeModel]:
        """
        Determines which topics are unlocked and ready to study next.
        A topic is unlocked if it is not completed and all of its direct prerequisites are completed.
        """
        completed_set = set(completed_ids)
        unlocked = []
        
        for n_id in graph.nodes:
            # Skip if already completed
            if n_id in completed_set:
                continue
                
            # Get direct prerequisites
            preds = list(graph.predecessors(n_id))
            
            # Unlocked if all prerequisites are completed
            if all(p_id in completed_set for p_id in preds):
                attrs = graph.nodes[n_id]
                unlocked.append(
                    TopicNodeModel(
                        id=n_id,
                        title=attrs["title"],
                        difficulty=attrs["difficulty"],
                        cognitive_load=attrs["cognitive_load"],
                        estimated_minutes=attrs["estimated_minutes"],
                        page_range=attrs["page_range"],
                        concept=attrs["concept"],
                        skill=attrs["skill"]
                    )
                )
                
        return unlocked
