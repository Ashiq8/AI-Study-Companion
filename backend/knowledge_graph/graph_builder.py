import networkx as nx
import logging
from typing import Dict, Any, List, Optional
from knowledge_graph.repository import KnowledgeGraphRepository

logger = logging.getLogger(__name__)

class KnowledgeGraphBuilder:
    def __init__(self, repository: Optional[KnowledgeGraphRepository] = None):
        self.repository = repository or KnowledgeGraphRepository()

    def build_graph(self) -> nx.DiGraph:
        """
        Loads topics and prerequisites from SQLite and builds a NetworkX DiGraph.
        Edges represent prerequisite relationships: Prerequisite ID -> Target ID (A -> B).
        """
        graph = nx.DiGraph()
        
        # 1. Load topics and add them as nodes
        topics = self.repository.get_all_topics()
        
        # Mappings for title-to-id and id-to-title resolving
        title_to_id: Dict[str, str] = {}
        id_to_title: Dict[str, str] = {}
        
        for t in topics:
            t_id = t["id"]
            t_title = t["title"]
            
            title_to_id[t_title.lower().strip()] = t_id
            id_to_title[t_id] = t_title
            
            # Add node to NetworkX graph with full metadata as properties
            graph.add_node(
                t_id,
                title=t_title,
                difficulty=t["difficulty"],
                cognitive_load=t["cognitive_load"],
                estimated_minutes=t["estimated_minutes"],
                page_range=[t["start_page"], t["end_page"]],
                concept=t["concept"],
                skill=t["skill"],
                external_prerequisites=[] # placeholder for non-existing topics
            )
            
        # 2. Load prerequisites and add edges
        prereqs = self.repository.get_all_prerequisites()
        
        for p in prereqs:
            target_id = p["lo_id"]
            prereq_title = p["prerequisite_topic_title"]
            prereq_key = prereq_title.lower().strip()
            
            if target_id not in graph:
                logger.warning(f"Target ID {target_id} not found in graph nodes. Skipping.")
                continue
                
            # If the prerequisite is an internal topic, add the edge: prereq_id -> target_id
            if prereq_key in title_to_id:
                prereq_id = title_to_id[prereq_key]
                graph.add_edge(prereq_id, target_id)
            else:
                # If external, append to external_prerequisites node property
                logger.info(f"Topic {target_id} has external prerequisite: '{prereq_title}'")
                graph.nodes[target_id]["external_prerequisites"].append(prereq_title)
                
        return graph
