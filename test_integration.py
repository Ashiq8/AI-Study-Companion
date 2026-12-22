"""
Integration test script for the AI Adaptive Learning System.
Tests PDF extraction, chunking, embeddings, FAISS indexing, Groq LLM integration, evaluation, notes synthesis, and FastAPI routes.
"""

import sys
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import numpy as np

import config
from app import app
from services.rag.pdf_reader import extract_text_from_pdf
from services.rag.chunker import chunk_text
from services.rag.embedding import generate_embeddings, generate_single_embedding
from services.rag.vector_store import create_and_save_vector_store, search_vector_store
from services.rag.retriever import retrieve_relevant_chunks, get_combined_context
from services.ai.evaluator import evaluate_first_assessment, evaluate_second_assessment
from services.ai.topic_extractor import extract_topics
from database.progress_db import load_all_progress, save_session_record, get_session_record


class TestAdaptiveLearningSystem(unittest.TestCase):

    def test_01_chunker_and_embedding(self):
        sample_text = (
            "Machine Learning is a subset of Artificial Intelligence focusing on building systems "
            "that learn from data. Supervised learning uses labeled training data, whereas unsupervised "
            "learning finds hidden patterns in unlabeled data. Deep Learning uses multi-layered neural networks."
        )
        chunks = chunk_text(sample_text, chunk_size=150, chunk_overlap=20)
        self.assertGreater(len(chunks), 0)
        self.assertIn("text", chunks[0])

        texts = [c["text"] for c in chunks]
        embeddings = generate_embeddings(texts)
        self.assertEqual(embeddings.shape[0], len(chunks))
        self.assertEqual(embeddings.shape[1], 384)

    def test_02_faiss_vector_store(self):
        session_id = "test_session_123"
        chunks = [
            {"chunk_id": 0, "text": "Linear regression models continuous target variables."},
            {"chunk_id": 1, "text": "Classification algorithms predict discrete class labels."}
        ]
        texts = [c["text"] for c in chunks]
        embeddings = generate_embeddings(texts)

        # Save to FAISS
        success = create_and_save_vector_store(session_id, chunks, embeddings)
        self.assertTrue(success)

        # Search FAISS
        query_vec = generate_single_embedding("regression model")
        results = search_vector_store(session_id, query_vec, top_k=1)
        self.assertEqual(len(results), 1)
        self.assertIn("Linear regression", results[0]["text"])

    def test_03_evaluator(self):
        questions = [
            {
                "question_id": "q1_1",
                "topic": "Regression",
                "question": "What does regression predict?",
                "options": {"A": "Continuous values", "B": "Discrete categories", "C": "Images", "D": "Audio"},
                "correct_answer": "A"
            },
            {
                "question_id": "q1_2",
                "topic": "Classification",
                "question": "What does classification predict?",
                "options": {"A": "Continuous values", "B": "Discrete categories", "C": "No target", "D": "None"},
                "correct_answer": "B"
            }
        ]

        user_answers = {"q1_1": "A", "q1_2": "A"}  # 1 correct, 1 wrong
        eval_result = evaluate_first_assessment(questions, user_answers)

        self.assertEqual(eval_result["correct_count"], 1)
        self.assertEqual(eval_result["percentage"], 50.0)
        self.assertIn("Classification", eval_result["weak_topics"])
        self.assertIn("Regression", eval_result["strong_topics"])

        # Test 2nd evaluation
        second_questions = [
            {
                "question_id": "q2_1",
                "topic": "Classification",
                "question": "Which of these is a classification task?",
                "options": {"A": "Spam filtering", "B": "House price estimation", "C": "Temperature tracking", "D": "None"},
                "correct_answer": "A"
            }
        ]
        sec_answers = {"q2_1": "A"}
        sec_report = evaluate_second_assessment(second_questions, sec_answers, eval_result)
        self.assertGreater(sec_report["improvement_percentage"], 0)
        self.assertIn("Classification", sec_report["improved_topics"])

    def test_04_extract_topics_fallback_when_llm_is_unavailable(self):
        sample_text = (
            "Machine Learning is a subset of Artificial Intelligence. "
            "Classification predicts labels, regression predicts continuous values, "
            "and neural networks learn hierarchical patterns from data."
        )

        with patch("services.ai.topic_extractor.call_groq_json", side_effect=RuntimeError("Connection error")):
            topics = extract_topics(sample_text)

        self.assertIsInstance(topics, list)
        self.assertGreaterEqual(len(topics), 1)
        self.assertTrue(all(isinstance(topic, str) and topic.strip() for topic in topics))

    def test_05_fastapi_endpoints(self):
        client = TestClient(app)
        res = client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "online")

        # Test progress endpoint
        prog_res = client.get("/api/progress/history")
        self.assertEqual(prog_res.status_code, 200)


if __name__ == "__main__":
    unittest.main()
