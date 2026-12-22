import unittest
from unittest.mock import patch

import numpy as np

from llm.prompt_builder import PromptBuilder
from rag.retriever import Retriever
from rag.vector_store import VectorStore
from knowledge_graph.graph_builder import KnowledgeGraphBuilder
from knowledge_graph.path_generator import LearningPathGenerator
from curriculum.topic_analyzer import TopicAnalyzer
from curriculum.metadata_extractor import MetadataExtractor
import fitz


class _InvalidIndex:
    ntotal = 3

    def search(self, query, k):
        return np.array([[0.0, 1.0, 2.0]], dtype=np.float32), np.array([[0, -1, 8]])


class _EmptyEmbedder:
    def generate_embeddings(self, texts):
        return []


class TestRagSafety(unittest.TestCase):
    def test_search_skips_invalid_faiss_indices(self):
        store = VectorStore()
        store.index = _InvalidIndex()
        store.chunks = ["supported context", "last stored chunk"]

        self.assertEqual(store.search([0.0], top_k=3), ["supported context"])

    def test_search_returns_empty_for_uninitialized_or_empty_index(self):
        store = VectorStore()
        self.assertEqual(store.search([0.0]), [])

        store.index = _InvalidIndex()
        store.chunks = []
        self.assertEqual(store.search([0.0]), [])
        self.assertEqual(store.search([0.0], top_k=0), [])

    def test_retriever_returns_empty_when_embedding_generation_is_empty(self):
        retriever = Retriever.__new__(Retriever)
        retriever.embedding_generator = _EmptyEmbedder()
        retriever.vector_store = VectorStore()

        self.assertEqual(retriever.retrieve("question"), [])
        self.assertEqual(retriever.retrieve("  "), [])

    def test_retriever_treats_missing_vector_files_as_empty_knowledge_base(self):
        with patch("rag.retriever.EmbeddingGenerator", return_value=_EmptyEmbedder()):
            with patch("rag.retriever.VectorStore") as vector_store_class:
                vector_store = vector_store_class.return_value
                vector_store.index = None
                vector_store.chunks = []
                vector_store.load.side_effect = FileNotFoundError

                retriever = Retriever()

        self.assertEqual(retriever.retrieve("question"), [])

    def test_prompt_refuses_to_answer_without_retrieved_context(self):
        expected = "I couldn't find this information in the uploaded document."
        self.assertEqual(PromptBuilder.build_prompt("question", ""), expected)
        self.assertEqual(PromptBuilder.build_prompt("question", "  \n"), expected)

    def test_graph_endpoints_can_serialize_topics_with_missing_metadata(self):
        class Repository:
            def get_all_topics(self):
                return [{
                    "id": "topic-1", "title": "Topic", "difficulty": None,
                    "cognitive_load": None, "estimated_minutes": None,
                    "start_page": None, "end_page": None, "concept": None, "skill": None,
                }]

            def get_all_prerequisites(self):
                return []

            def get_all_unlocks(self):
                return []

        graph = KnowledgeGraphBuilder(Repository()).build_graph()
        path = LearningPathGenerator().generate_learning_path(graph, "topic-1")

        self.assertEqual(len(path), 1)
        self.assertIsNone(path[0].cognitive_load)
        self.assertEqual(path[0].page_range, [None, None])

    def test_curriculum_relationships_are_limited_to_known_course_titles(self):
        class LLM:
            def generate(self, prompt):
                return (
                    '{"prerequisites":[" project overview ","Invented Topic"],'
                    '"unlocks":["Order Management","Unsupported Topic"]}'
                )

        topic = TopicAnalyzer(LLM()).analyze_topic(
            book_title="Course",
            chapter_title="Chapter",
            topic_title="Current Topic",
            raw_text="Source text about a current topic.",
            start_page=1,
            end_page=1,
            subtopics=[],
            known_topic_titles=["Project Overview", "Current Topic", "Order Management"],
        )

        self.assertEqual(topic.prerequisites, ["Project Overview"])
        self.assertEqual(topic.unlocks, ["Order Management"])

    def test_manifest_order_contains_every_extracted_topic_without_unknowns(self):
        class LLM:
            def generate(self, prompt):
                return (
                    '{"title":"Course","manifest":{'
                    '"recommended_learning_order":["Second","Unknown","second"]}}'
                )

        doc = fitz.open()
        doc.new_page()
        try:
            _, manifest = MetadataExtractor(LLM()).extract_metadata(
                doc, ["First", "Second", "Third"], total_chapters=1
            )
        finally:
            doc.close()

        self.assertEqual(manifest.recommended_learning_order, ["Second", "First", "Third"])



if __name__ == "__main__":
    unittest.main()
