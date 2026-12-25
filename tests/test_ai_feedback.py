"""Tests for AI conversation feedback helpers (no network calls needed)."""

import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))

import ai_feedback


class TestAiFeedback(unittest.TestCase):
    def test_build_messages_includes_transcript_and_hindi_rule(self):
        transcript = [
            {
                "question": "आप कैसे हैं?",
                "expected": "मैं ठीक हूँ।",
                "answer": "main thik hu",
                "skipped": False,
                "open": False,
            },
            {
                "question": "आप कहाँ से हैं?",
                "expected": "मैं मिशिगन से हूँ।",
                "answer": "",
                "skipped": True,
                "open": True,
            },
        ]
        messages = ai_feedback.build_messages(
            transcript, {"chapter": "2.2", "title": "अभिवादन और परिचय"}
        )
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("हिंदी", messages[0]["content"])
        self.assertIn("JSON", messages[0]["content"])
        user = messages[1]["content"]
        self.assertIn("आप कैसे हैं?", user)
        self.assertIn("main thik hu", user)
        self.assertIn("(छोड़ दिया)", user)
        self.assertIn("2.2", user)

    def test_learned_vocab_context_up_to_chapter(self):
        vocab_22 = ai_feedback.load_learned_vocab("2.2")
        self.assertIn("greetings-p1", vocab_22)
        self.assertIn("introductions-p1", vocab_22)
        self.assertIn("नमस्ते", vocab_22)
        self.assertNotIn("all-words", vocab_22)
        self.assertNotIn("3.2-family", vocab_22)
        self.assertNotIn("2.3-numbers", vocab_22)

        vocab_24 = ai_feedback.load_learned_vocab("2.4")
        self.assertIn("2.3-numbers", vocab_24)
        self.assertNotIn("2.5-study-abroad", vocab_24)

        vocab_32 = ai_feedback.load_learned_vocab("3.2")
        self.assertIn("3.2-family", vocab_32)
        self.assertIn("2.3-numbers", vocab_32)

    def test_build_messages_includes_learned_vocab(self):
        vocab = ai_feedback.load_learned_vocab("2.2")
        messages = ai_feedback.build_messages(
            [{"question": "नमस्ते?", "expected": "नमस्ते", "answer": "नमस्ते"}],
            {"chapter": "2.2", "title": "अभिवादन"},
            vocab=vocab,
        )
        self.assertIn("अब तक सीखे", messages[1]["content"])
        self.assertIn("नमस्ते = Hello", messages[1]["content"])

    def test_parse_feedback_json_with_code_fence(self):
        content = """```json
        {
          "score": 78,
          "summary": "आपने अच्छा किया।",
          "suggestions": [
            {"question": "आप कैसे हैं?", "your_answer": "main thik hu", "better": "मैं ठीक हूँ।", "why": "हूँ की मात्रा।"}
          ]
        }
        ```"""
        feedback = ai_feedback.parse_feedback(content)
        self.assertEqual(feedback["score"], 78)
        self.assertEqual(feedback["summary"], "आपने अच्छा किया।")
        self.assertEqual(len(feedback["suggestions"]), 1)
        self.assertEqual(feedback["suggestions"][0]["better"], "मैं ठीक हूँ।")

    def test_parse_feedback_clamps_score_and_accepts_string_suggestion(self):
        content = json.dumps(
            {
                "score": 150,
                "summary": "ठीक है।",
                "suggestions": ["नमस्ते की जगह नमस्ते जी कहिए।"],
            }
        )
        feedback = ai_feedback.parse_feedback(content)
        self.assertEqual(feedback["score"], 100)
        self.assertEqual(feedback["suggestions"][0]["why"], "नमस्ते की जगह नमस्ते जी कहिए।")

    def test_parse_feedback_plain_text_fallback(self):
        feedback = ai_feedback.parse_feedback("यह सिर्फ़ सादा टेक्स्ट है।")
        self.assertIsNone(feedback["score"])
        self.assertEqual(feedback["summary"], "यह सिर्फ़ सादा टेक्स्ट है।")
        self.assertEqual(feedback["suggestions"], [])

    def test_grade_conversation_requires_key(self):
        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": ""}):
            with self.assertRaises(ai_feedback.FeedbackError) as ctx:
                ai_feedback.grade_conversation(
                    [{"question": "नमस्ते?", "answer": "नमस्ते"}], None
                )
            self.assertEqual(ctx.exception.code, "missing_api_key")

    def test_grade_conversation_rejects_empty_transcript(self):
        with self.assertRaises(ai_feedback.FeedbackError) as ctx:
            ai_feedback.grade_conversation([], None, api_key="dummy")
        self.assertEqual(ctx.exception.code, "empty_transcript")

    def test_grade_conversation_parses_openrouter_reply(self):
        content = json.dumps(
            {
                "score": 85,
                "summary": "बहुत अच्छा।",
                "suggestions": [],
            }
        )
        fake_resp = mock.MagicMock()
        fake_resp.read.return_value = json.dumps(
            {"choices": [{"message": {"content": content}}]}
        ).encode("utf-8")
        fake_resp.__enter__.return_value = fake_resp
        with mock.patch("ai_feedback.urllib.request.urlopen", return_value=fake_resp) as urlopen:
            feedback = ai_feedback.grade_conversation(
                [{"question": "नमस्ते!", "expected": "नमस्ते", "answer": "namaste"}],
                {"chapter": "2.2", "title": "अभिवादन और परिचय"},
                api_key="test-key",
            )
            self.assertEqual(feedback["score"], 85)
            self.assertEqual(feedback["summary"], "बहुत अच्छा।")
            self.assertEqual(urlopen.call_count, 1)
            request = urlopen.call_args[0][0]
            sent = request.data.decode("utf-8")
            self.assertIn("deepseek/deepseek-v4.1-flash-1214", sent)
            self.assertIn("अब तक सीखे", sent)
            self.assertIn("नमस्ते = Hello", sent)
            self.assertNotIn("test-key", sent)


if __name__ == "__main__":
    unittest.main()
