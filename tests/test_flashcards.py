"""
Unit tests for the core flashcard logic in flashcards.py.

Run with: python3 -m pytest tests/test_flashcards.py -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from flashcards import (
    load_cards,
    normalize,
    accept_variants,
    transliterate_hindi,
    hinglish_variants,
    accepted_answers,
    shuffle_no_repeat,
)


class TestNormalize(unittest.TestCase):
    def test_lowercase_and_strip_punctuation(self):
        self.assertEqual(normalize("Hello."), "hello")
        self.assertEqual(normalize("  What?! "), "what")
        self.assertEqual(normalize("to Go"), "to go")


class TestAcceptVariants(unittest.TestCase):
    def test_english_variants(self):
        variants = accept_variants("to walk / to go (v.)")
        self.assertIn("to walk", variants)
        self.assertIn("to go", variants)
        self.assertIn("walk", variants)
        self.assertIn("go", variants)
        self.assertNotIn("v", variants)

    def test_simple_english(self):
        variants = accept_variants("Hello (n.)")
        self.assertIn("hello", variants)


class TestTransliterateHindi(unittest.TestCase):
    def test_common_words(self):
        self.assertEqual(transliterate_hindi("नमस्ते"), "namaste")
        self.assertEqual(transliterate_hindi("पानी"), "paanee")
        self.assertEqual(transliterate_hindi("या"), "yaa")

    def test_phrases(self):
        self.assertIn("sab", transliterate_hindi("सब ठीक है"))
        self.assertIn("theek", transliterate_hindi("सब ठीक है"))
        self.assertIn("hai", transliterate_hindi("सब ठीक है"))


class TestHinglishVariants(unittest.TestCase):
    def test_relaxations(self):
        variants = hinglish_variants("नमस्ते")
        self.assertTrue(any("namaste" in v for v in variants))

    def test_common_typed_spellings(self):
        self.assertIn("ladkaa", hinglish_variants("लड़का"))
        self.assertIn("ladka", hinglish_variants("लड़का"))
        self.assertIn("larakaa", hinglish_variants("लड़का"))
        self.assertIn("sadak", hinglish_variants("सड़क"))
        self.assertIn("darwaza", hinglish_variants("दरवाज़ा"))
        self.assertIn("darwaaza", hinglish_variants("दरवाज़ा"))
        self.assertIn("raajniiti shastr", hinglish_variants("राजनीति शास्त्र"))
        self.assertIn("rajniti shastr", hinglish_variants("राजनीति शास्त्र"))
        self.assertIn("kamra", hinglish_variants("कमरा"))
        self.assertIn("kahoon", hinglish_variants("कहाँ"))
        self.assertIn("kahan", hinglish_variants("कहाँ"))
        self.assertIn("aapka", hinglish_variants("आपका"))
        self.assertIn("chhah", hinglish_variants("छह"))
        self.assertIn("shuunya", hinglish_variants("शून्य"))


class TestAcceptedAnswers(unittest.TestCase):
    def test_hi_en_mode(self):
        answers = accepted_answers("नमस्ते", "Hello", "hi-en")
        self.assertIn("hello", answers)
        self.assertNotIn("namaste", answers)

    def test_en_hi_mode(self):
        answers = accepted_answers("नमस्ते", "Hello", "en-hi")
        # User might type Devanagari or Hinglish
        self.assertIn("namaste", answers)
        self.assertIn(normalize("नमस्ते"), answers)


class TestShuffleNoRepeat(unittest.TestCase):
    def test_no_consecutive_duplicates(self):
        cards = [("a", "1"), ("a", "1"), ("b", "2"), ("b", "2"), ("c", "3")]
        shuffled = shuffle_no_repeat(cards)
        for i in range(len(shuffled) - 1):
            self.assertNotEqual(shuffled[i], shuffled[i + 1])


class TestLoadCards(unittest.TestCase):
    def test_loads_single_file(self):
        path = Path(__file__).parent.parent / "vocab" / "greetings-p1.txt"
        cards = load_cards(str(path))
        self.assertGreater(len(cards), 0)
        for hindi, english in cards:
            self.assertTrue(hindi)
            self.assertTrue(english)

    def test_loads_directory(self):
        path = Path(__file__).parent.parent / "vocab"
        cards = load_cards(str(path))
        self.assertGreater(len(cards), 0)


if __name__ == "__main__":
    unittest.main()
