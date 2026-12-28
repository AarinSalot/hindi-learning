"""
Basic tests for the Flask server.

Run with: python3 -m unittest tests/test_server.py -v
"""

import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))

import server
from ai_feedback import FeedbackError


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

    def test_health_static_on_vercel(self):
        with mock.patch.dict(os.environ, {"VERCEL": "1"}):
            res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertFalse(body["ok"])
        self.assertEqual(body["mode"], "static")

    def test_security_headers(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(res.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(res.headers.get("X-Robots-Tag"), "noindex, nofollow, noarchive")

    def test_static_allowlist_and_pwa_assets(self):
        self.assertEqual(self.client.get("/flashcards.html").status_code, 200)
        self.assertEqual(self.client.get("/manifest.webmanifest").status_code, 200)
        self.assertEqual(self.client.get("/sw.js").status_code, 200)
        self.assertEqual(self.client.get("/icons/icon-192.png").status_code, 200)
        self.assertEqual(self.client.get("/vocab/lists.txt").status_code, 200)
        robots = self.client.get("/robots.txt")
        self.assertEqual(robots.status_code, 200)
        self.assertIn("Disallow: /", robots.get_data(as_text=True))
        self.assertEqual(self.client.get("/server.py").status_code, 404)
        self.assertEqual(self.client.get("/ai_feedback.py").status_code, 404)
        self.assertEqual(self.client.get("/static/server.py").status_code, 404)
        self.assertEqual(self.client.get("/tests/browser.test.js").status_code, 404)

    def test_static_mode_blocks_sqlite_apis(self):
        with mock.patch.dict(os.environ, {"VERCEL": "1"}):
            res = self.client.get("/api/lists")
        self.assertEqual(res.status_code, 404)

    def test_feedback_fails_closed_on_vercel_without_passcode(self):
        payload = {"transcript": [{"question": "नमस्ते?", "answer": "नमस्ते"}]}
        with mock.patch.dict(os.environ, {"VERCEL": "1"}):
            os.environ.pop("APP_PASSCODE", None)
            res = self.client.post("/api/conversation-feedback", json=payload)
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.get_json()["error"], "passcode_not_configured")

    def test_feedback_passcode(self):
        payload = {"scenario": {"chapter": "2.2"}, "transcript": [{"question": "नमस्ते?", "answer": "नमस्ते"}]}
        fake = {"score": 90, "summary": "अच्छा", "suggestions": []}
        with mock.patch.dict(os.environ, {"APP_PASSCODE": "test-secret"}):
            res = self.client.post("/api/conversation-feedback", json=payload)
            self.assertEqual(res.status_code, 401)
            self.assertEqual(res.get_json()["error"], "passcode_required")

            res = self.client.post(
                "/api/conversation-feedback", json=payload, headers={"X-App-Passcode": "wrong"}
            )
            self.assertEqual(res.status_code, 401)
            self.assertEqual(res.get_json()["error"], "invalid_passcode")

            with mock.patch.object(server, "grade_conversation", return_value=fake):
                res = self.client.post(
                    "/api/conversation-feedback",
                    json=payload,
                    headers={"X-App-Passcode": "test-secret"},
                )
            self.assertEqual(res.status_code, 200)
            self.assertTrue(res.get_json()["ok"])

    def test_all_words_list(self):
        res = self.client.get("/api/lists")
        self.assertEqual(res.status_code, 200)
        self.assertIn("all-words", res.get_json())
        self.assertNotIn("2.6-household", res.get_json())

        conn = sqlite3.connect(self.db_path)
        total_non_all = conn.execute(
            "SELECT COUNT(*) FROM cards WHERE list != 'all-words'"
        ).fetchone()[0]
        all_words = conn.execute(
            "SELECT COUNT(*) FROM cards WHERE list = 'all-words'"
        ).fetchone()[0]
        conn.close()
        self.assertGreater(all_words, 0)

        all_res = self.client.get("/api/cards")
        self.assertEqual(all_res.status_code, 200)
        self.assertEqual(len(all_res.get_json()), total_non_all)

        all_words_res = self.client.get("/api/cards?list=all-words")
        self.assertEqual(all_words_res.status_code, 200)
        self.assertEqual(len(all_words_res.get_json()), all_words)

    def test_conversation_feedback(self):
        fake = {"score": 80, "summary": "अच्छा!", "suggestions": []}
        with mock.patch.object(server, "grade_conversation", return_value=fake):
            res = self.client.post(
                "/api/conversation-feedback",
                json={"scenario": {"chapter": "2.2"}, "transcript": [{"question": "नमस्ते?", "answer": "नमस्ते"}]},
            )
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["feedback"]["score"], 80)

    def test_conversation_feedback_missing_key(self):
        with mock.patch.object(
            server, "grade_conversation", side_effect=FeedbackError("missing_api_key")
        ):
            res = self.client.post(
                "/api/conversation-feedback",
                json={"transcript": [{"question": "नमस्ते?", "answer": "नमस्ते"}]},
            )
        self.assertEqual(res.status_code, 500)
        self.assertEqual(res.get_json()["error"], "missing_api_key")


if __name__ == "__main__":
    unittest.main()
