"""
Unit tests for stats.py.

Run with: python3 -m pytest tests/test_stats.py -v
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from stats import load_log, summarize


class TestLoadLog(unittest.TestCase):
    def test_loads_valid_jsonl(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as fh:
            fh.write(json.dumps({"hindi": "नमस्ते", "english": "Hello", "dir": "hi-en", "correct": True}) + "\n")
            fh.write(json.dumps({"hindi": "पानी", "english": "Water", "dir": "en-hi", "correct": False}) + "\n")
            path = fh.name
        attempts = load_log(path)
        Path(path).unlink()
        self.assertEqual(len(attempts), 2)
        self.assertTrue(attempts[0]["correct"])

    def test_missing_file_returns_empty(self):
        attempts = load_log("/tmp/definitely-does-not-exist.jsonl")
        self.assertEqual(attempts, [])


class TestSummarize(unittest.TestCase):
    def test_no_crash(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as fh:
            fh.write(json.dumps({"hindi": "नमस्ते", "english": "Hello", "dir": "hi-en", "correct": True}) + "\n")
            fh.write(json.dumps({"hindi": "नमस्ते", "english": "Hello", "dir": "en-hi", "correct": False}) + "\n")
            path = fh.name
        attempts = load_log(path)
        summarize(attempts)
        Path(path).unlink()


if __name__ == "__main__":
    unittest.main()
