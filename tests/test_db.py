"""
Unit tests for flashcards_db.py.

Run with: python3 -m pytest tests/test_db.py -v
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from flashcards_db import load_db, save_db, record_attempt, overrides_for


class TestDB(unittest.TestCase):
    def setUp(self):
        self.path = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False).name

    def tearDown(self):
        if os.path.exists(self.path):
            os.remove(self.path)

    def test_persists_overrides(self):
        db = load_db(self.path)
        record_attempt(db, "ठीक", "Okay", "en-hi", False)
        record_attempt(db, "ठीक", "Okay", "en-hi", True, override="thiik")
        save_db(db, self.path)

        db2 = load_db(self.path)
        self.assertIn("thiik", overrides_for(db2, "ठीक", "Okay", "en-hi"))

    def test_records_attempt_counts(self):
        db = load_db(self.path)
        record_attempt(db, "नमस्ते", "Hello", "hi-en", True)
        record_attempt(db, "नमस्ते", "Hello", "hi-en", False)
        card = db["cards"]["नमस्ते | Hello"]["hi-en"]
        self.assertEqual(card["attempts"], 2)
        self.assertEqual(card["correct"], 1)
        self.assertEqual(card["wrong"], 1)


if __name__ == "__main__":
    unittest.main()
