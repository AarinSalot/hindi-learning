"""
Basic tests for the Flask server.

Run with: python3 -m unittest tests/test_server.py -v
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import server


class TestServer(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".sqlite")
        server.app.config["TESTING"] = True
        server.DATABASE = Path(self.db_path)
        self.client = server.app.test_client()
        server.init_db()

    def tearDown(self):
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def test_health(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["ok"], True)

    def test_lists_and_cards(self):
        res = self.client.get("/api/lists")
        self.assertEqual(res.status_code, 200)
        self.assertIn("greetings-p1", res.get_json())
        self.assertIn("introductions-p1", res.get_json())

        res = self.client.get("/api/cards?list=greetings-p1")
        self.assertEqual(res.status_code, 200)
        cards = res.get_json()
        self.assertGreater(len(cards), 0)

    def test_override(self):
        res = self.client.post(
            "/api/override",
            json={"hindi": "ठीक", "english": "Okay (adj.)", "direction": "en-hi", "answer": "thiik"},
        )
        self.assertEqual(res.status_code, 200)

        res = self.client.get(
            "/api/overrides",
            query_string={"hindi": "ठीक", "english": "Okay (adj.)", "direction": "en-hi"},
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("thiik", res.get_json())

    def test_attempt(self):
        res = self.client.post(
            "/api/attempt",
            json={
                "hindi": "नमस्ते",
                "english": "Hello (n.)",
                "direction": "hi-en",
                "correct": True,
            },
        )
        self.assertEqual(res.status_code, 200)


if __name__ == "__main__":
    unittest.main()
