import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient


class TestApiContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_cwd = Path.cwd()
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="ai-study-api-")
        cls.test_root = Path(cls.temp_dir.name)
        source_db = Path(__file__).parent / "curriculum.db"
        shutil.copyfile(source_db, cls.test_root / "curriculum.db")
        os.chdir(cls.test_root)

        from app.main import app

        cls.app = app
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        os.chdir(cls.original_cwd)
        cls.temp_dir.cleanup()

    def test_health_endpoint(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("message", response.json())

    def test_major_module_routes_are_registered(self):
        routes = set()
        for route in self.app.routes:
            if hasattr(route, "path"):
                routes.add(route.path)
            elif hasattr(route, "original_router"):
                prefix = route.include_context.prefix
                routes.update(prefix + child.path for child in route.original_router.routes)
        expected = {
            "/upload", "/curriculum/extract", "/curriculum/extract/file", "/graph/analyze", "/graph/topic/{id}",
            "/student/create", "/assessment/start", "/roadmap/generate", "/mentor/chat",
            "/revision/generate", "/interview/start", "/projects/recommend",
        }
        self.assertTrue(expected.issubset(routes), expected - routes)

    def test_graph_handles_missing_curriculum_metadata(self):
        conn = sqlite3.connect("curriculum.db")
        try:
            row = conn.execute(
                "SELECT id FROM learning_objects "
                "WHERE cognitive_load IS NULL OR start_page IS NULL OR end_page IS NULL LIMIT 1"
            ).fetchone()
        finally:
            conn.close()

        self.assertIsNotNone(row, "Expected a source row with optional metadata missing")
        self.assertEqual(self.client.get(f"/graph/topic/{row[0]}").status_code, 200)
        self.assertEqual(self.client.get("/graph/next").status_code, 200)

    def test_invalid_module_requests_return_validation_errors(self):
        paths = [
            "/curriculum/extract", "/assessment/start", "/roadmap/generate", "/mentor/chat",
            "/revision/generate", "/interview/start", "/projects/recommend",
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(self.client.post(path, json={}).status_code, 422)


if __name__ == "__main__":
    unittest.main()
