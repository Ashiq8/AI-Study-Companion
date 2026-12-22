from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import os
from knowledge_graph.repository import KnowledgeGraphRepository
from knowledge_graph.graph_builder import KnowledgeGraphBuilder
from knowledge_graph.graph_analyzer import KnowledgeGraphAnalyzer
from knowledge_graph.path_generator import LearningPathGenerator
from knowledge_graph.models import (
    TopicDetailsResponse, TopicNodeModel, GraphAnalysisResponse, 
    LearningPathResponse, NextTopicsResponse
)

router = APIRouter(prefix="/graph", tags=["Knowledge Graph"])

def get_graph():
    """Helper to build the current graph. Raises 400 if database doesn't exist."""
    db_path = "curriculum.db"
    if not os.path.exists(db_path):
        raise HTTPException(
            status_code=400,
            detail="Knowledge base is empty. Please upload a textbook PDF first to extract a curriculum."
        )
    try:
        repo = KnowledgeGraphRepository(db_path)
        builder = KnowledgeGraphBuilder(repo)
        return builder.build_graph()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to build Knowledge Graph: {str(e)}"
        )

@router.get("/analyze", response_model=GraphAnalysisResponse)
async def analyze_graph():
    """
    Analyzes the Knowledge Graph for health, checking node/edge count, cycles,
    and returns a global topological study order if acyclic.
    """
    graph = get_graph()
    analyzer = KnowledgeGraphAnalyzer()
    
    is_acyclic, cycles = analyzer.check_cycles(graph)
    
    topological_order = []
    if is_acyclic:
        try:
            topo_nodes = analyzer.get_topological_order(graph)
            # Map node IDs to titles for the response
            topological_order = [graph.nodes[n]["title"] for n in topo_nodes]
        except Exception:
            pass
            
    return GraphAnalysisResponse(
        total_nodes=graph.number_of_nodes(),
        total_edges=graph.number_of_edges(),
        is_acyclic=is_acyclic,
        cycles=cycles,
        topological_order=topological_order
    )

@router.get("/topic/{id}", response_model=TopicDetailsResponse)
async def get_topic_details(id: str):
    """
    Returns node metadata, direct prerequisites/unlocks, and transitive
    prerequisites/unlocks for a specific topic ID.
    """
    graph = get_graph()
    if id not in graph:
        raise HTTPException(
            status_code=404,
            detail=f"Topic with ID '{id}' not found in the Knowledge Graph."
        )
        
    analyzer = KnowledgeGraphAnalyzer()
    attrs = graph.nodes[id]
    
    topic_node = TopicNodeModel(
        id=id,
        title=attrs["title"],
        difficulty=attrs["difficulty"],
        cognitive_load=attrs["cognitive_load"],
        estimated_minutes=attrs["estimated_minutes"],
        page_range=attrs["page_range"],
        concept=attrs["concept"],
        skill=attrs["skill"]
    )
    
    return TopicDetailsResponse(
        topic=topic_node,
        direct_prerequisites=analyzer.get_direct_prerequisites(graph, id),
        direct_unlocks=analyzer.get_direct_unlocks(graph, id),
        all_transitive_prerequisites=analyzer.get_transitive_prerequisites(graph, id),
        all_transitive_unlocks=analyzer.get_transitive_unlocks(graph, id)
    )

@router.get("/path/{topic_id}", response_model=LearningPathResponse)
async def get_learning_path(topic_id: str):
    """
    Generates a recommended topologically sorted study path of topics 
    needed to master the target topic ID.
    """
    graph = get_graph()
    if topic_id not in graph:
        raise HTTPException(
            status_code=404,
            detail=f"Target topic ID '{topic_id}' not found in the Knowledge Graph."
        )
        
    generator = LearningPathGenerator()
    path = generator.generate_learning_path(graph, topic_id)
    
    estimated_total_minutes = sum(t.estimated_minutes or 0 for t in path)
    target_title = graph.nodes[topic_id]["title"]
    
    return LearningPathResponse(
        target_topic_id=topic_id,
        target_topic_title=target_title,
        estimated_total_minutes=estimated_total_minutes,
        path=path
    )

@router.get("/next", response_model=NextTopicsResponse)
async def get_next_unlocked_topics(completed_ids: Optional[str] = Query(None, description="Comma-separated list of completed topic IDs")):
    """
    Given a list of completed topic IDs, recommends which topics are now 
    unlocked and ready to be studied next.
    """
    graph = get_graph()
    ids_list = []
    if completed_ids:
        ids_list = [i.strip() for i in completed_ids.split(",") if i.strip()]
        
    generator = LearningPathGenerator()
    unlocked = generator.get_next_topics(graph, ids_list)
    
    return NextTopicsResponse(
        completed_ids=ids_list,
        unlocked_topics=unlocked
    )
