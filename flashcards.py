#!/usr/bin/env python3
"""
Simple Hindi <-> English flashcard drill.

Vocab files are plain text with one card per line:

    हिंदी शब्द | English meaning

Lines starting with # or that are blank are ignored.
The left side is treated as the Hindi side and the right side as the English side.
"""

import argparse
import glob
import json
import os
import random
import re
import sys
import time

from flashcards_db import DEFAULT_DB_PATH, load_db, save_db, record_attempt, overrides_for


def load_cards(path):
    """Load cards from a single file or directory of .txt files."""
    cards = []
    files = []

    if os.path.isdir(path):
        files = sorted(glob.glob(os.path.join(path, "*.txt")))
    elif os.path.isfile(path):
        files = [path]
    else:
        raise FileNotFoundError(f"No such file or directory: {path}")

    for f in files:
        with open(f, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = [p.strip() for p in line.split("|", 1)]
                if len(parts) != 2:
                    continue
                cards.append((parts[0], parts[1]))

    return cards


def normalize(s):
    """Lowercase and strip extra punctuation for fuzzy comparison."""
    return re.sub(r"[^\w\s]", "", s.lower()).strip()


def read_input(prompt):
    """Read a line, treating EOF as a quit command."""
    try:
        return input(prompt).strip()
    except EOFError:
        return "q"


def accept_variants(answer):
    """Return a set of acceptable simplified forms for an answer string."""
    variants = set()
    # Drop parenthetical grammar notes, e.g. "Hello (n.)" -> "Hello"
    base = re.split(r"\s*\(", answer)[0].strip()
    variants.add(normalize(base))
    # Split alternatives on "/", e.g. "to walk / to go"
    for part in answer.split("/"):
        part = re.split(r"\s*\(", part)[0].strip()
        variants.add(normalize(part))
        # Also accept without leading "to " on verbs
        if part.lower().startswith("to "):
            variants.add(normalize(part[3:]))
    return variants


def transliterate_hindi(text):
    """Convert Devanagari to a rough Hinglish romanization."""
    independent_vowels = {
        "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
        "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    }
    dep_vowels = {
        "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo",
        "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    }
    consonants = {
        "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
        "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
        "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
        "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
        "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
        "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
        "ष": "sh", "स": "s", "ह": "h", "क्ष": "ksh", "त्र": "tr",
        "ज्ञ": "gya", "ड़": "d", "ढ़": "dh", "फ़": "f", "ज़": "z",
    }
    modifiers = {"ं": "n", "ः": "h", "ँ": "n"}
    virama = "्"

    out = []
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]
        two = text[i : i + 2]

        if two in consonants:
            c = two
            i += 2
        elif ch in consonants:
            c = ch
            i += 1
        else:
            if ch in independent_vowels:
                out.append(independent_vowels[ch])
            elif ch in modifiers and out:
                out.append(modifiers[ch])
            elif ch.isspace():
                out.append(" ")
            i += 1
            continue

        # c is one or two-character consonant cluster
        s = consonants[c]
        nxt = text[i] if i < n else ""

        if nxt == virama:
            # consonant with explicit halant: no vowel (e.g. स् in मस्ते)
            out.append(s)
            i += 1
        elif nxt in dep_vowels:
            out.append(s + dep_vowels[nxt])
            i += 1
        else:
            # If another consonant follows, this syllable uses its inherent 'a'.
            # Otherwise (final/space/punctuation), drop the final 'a' to match
            # how people type Hinglish; variants add it back.
            if nxt and (nxt in consonants or nxt in modifiers):
                out.append(s + "a")
            else:
                out.append(s)

    return "".join(out).strip()


def hinglish_variants(hindi):
    """Return accepted romanized Hinglish spellings for a Hindi phrase."""
    variants = set()

    def add(s):
        n = normalize(s)
        if n:
            variants.add(n)

    vowel_rules = [
        lambda s: re.sub(r"aa", "a", s),
        # shorten aa only before a consonant cluster (shaastr -> shastr, keep raaj)
        lambda s: re.sub(r"aa(?=[^aeiou\s]{2})", "a", s),
        # nasalized final -aan is often typed -oon/-on (kahaan -> kahoon/kahon)
        lambda s: re.sub(r"aan(?=\s|$)", "oon", s),
        lambda s: re.sub(r"aan(?=\s|$)", "on", s),
        lambda s: re.sub(r"ee", "i", s),
        lambda s: re.sub(r"ee", "ii", s),
        lambda s: re.sub(r"oo", "u", s),
        lambda s: re.sub(r"oo", "o", s),
        lambda s: re.sub(r"oo", "uu", s),
        lambda s: re.sub(r"aa([ \-][^aeiou])", r"a\1", s),
        lambda s: re.sub(r"([^aeiou])anaa?$", r"\1na", s),
        lambda s: re.sub(r"([^aeiou])anaa?$", r"\1n", s),
        # Hinglish often drops the inherent 'a' between consonants
        lambda s: re.sub(r"([aeiou][^aeiou\s])a(?=[^aeiou\s])", r"\1", s),
    ]

    consonant_rules = [
        (r"chh", "ch"), (r"kh", "k"), (r"gh", "g"), (r"th", "t"),
        (r"dh", "d"), (r"ph", "p"), (r"bh", "b"), (r"v", "w"), (r"z", "j"),
    ]

    def partial_aa(s):
        parts = s.split("aa")
        k = len(parts) - 1
        if k < 1 or k > 5:
            return [s]
        out = []
        for mask in range(1 << k):
            res = parts[0]
            for i in range(k):
                res += "a" if (mask & (1 << i)) else "aa"
                res += parts[i + 1]
            out.append(res)
        return out

    def expand(start, depth=3):
        forms = {start}
        for _ in range(depth):
            for form in list(forms):
                for rule in vowel_rules:
                    nxt = rule(form)
                    if nxt and nxt != form:
                        forms.add(nxt)
                if form and form[-1] not in "aeiou":
                    forms.add(form + "a")
        for form in list(forms):
            forms.update(partial_aa(form))
        return list(forms)

    def expand_consonants(start, depth=3):
        forms = {start}
        for _ in range(depth):
            for form in list(forms):
                for pat, rep in consonant_rules:
                    nxt = re.sub(pat, rep, form)
                    if nxt and nxt != form:
                        forms.add(nxt)
        return list(forms)

    bases = [
        transliterate_hindi(hindi),
        transliterate_hindi(hindi.replace("ड़", "र")),
    ]

    for base in bases:
        for form in expand(base):
            add(form)
            for cform in expand_consonants(form):
                for rform in expand(cform):
                    add(rform)

    return variants


def accepted_answers(hindi, english, direction, override_list=None):
    """All acceptable answers for a card, including English and Hinglish."""
    answers = set()
    if direction == "en-hi":
        # English -> Hindi: accept real Hindi and Hinglish romanization.
        answers |= hinglish_variants(hindi)
        answers.add(normalize(hindi))
    else:
        # Hindi -> English: accept only English meanings.
        answers |= accept_variants(english)
    if override_list:
        answers.update(normalize(o) for o in override_list)
    return answers


def prompt_direction():
    print("\nChoose direction:")
    print("  1. Hindi -> English")
    print("  2. English -> Hindi")
    while True:
        choice = input("> ").strip()
        if choice in ("1", "hindi", "h"):
            return "hi-en"
        if choice in ("2", "english", "e"):
            return "en-hi"
        print("Enter 1 or 2.")


def shuffle_no_repeat(cards):
    """Shuffle cards so no two consecutive cards are identical."""
    items = list(cards)
    if len(items) < 3:
        random.shuffle(items)
        return items

    while True:
        random.shuffle(items)
        if all(items[i] != items[i + 1] for i in range(len(items) - 1)):
            return items


def run_session(cards, direction, log_path, db_path=DEFAULT_DB_PATH, db=None):
    db = db or load_db(db_path)
    cards = shuffle_no_repeat(cards)
    total = len(cards)
    correct = 0
    wrong = []

    def log_attempt(hindi, english, is_correct, elapsed_ms):
        entry = {
            "hindi": hindi,
            "english": english,
            "dir": direction,
            "correct": is_correct,
            "elapsed_ms": elapsed_ms,
            "ts": time.time(),
        }
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


    prompt_label = "Hindi" if direction == "hi-en" else "English"
    answer_label = "English" if direction == "hi-en" else "Hindi"

    print(f"\n{total} cards. Type the {answer_label} meaning and press Enter.")
    print("Type 'q' to quit, 's' to skip.\n")

    try:
        for i, (hindi, english) in enumerate(cards, 1):
            front, back = (hindi, english) if direction == "hi-en" else (english, hindi)
            print(f"[{i}/{total}] ({prompt_label}) {front}")
            answer = read_input("? ")

            if answer.lower() == "q":
                break
            if answer.lower() == "s":
                print(f"  Skipped. Answer: {back}\n")
                wrong.append((hindi, english))
                record_attempt(db, hindi, english, direction, False)
                continue

            accepted = accepted_answers(hindi, english, direction, overrides_for(db, hindi, english, direction))
            if normalize(answer) in accepted:
                print("  ✅ Correct!\n")
                correct += 1
                record_attempt(db, hindi, english, direction, True)
                log_attempt(hindi, english, True, 0)
            else:
                print(f"  ❌ Correct answer: {back}\n")
                wrong.append((hindi, english))
                record_attempt(db, hindi, english, direction, False)
                log_attempt(hindi, english, False, 0)
                override = read_input("  Override (mark correct anyway)? y/n ").strip().lower()
                if override == "y":
                    wrong.pop()
                    correct += 1
                    record_attempt(db, hindi, english, direction, True, override=answer)
                    print("  Marked correct.\n")
    finally:
        save_db(db, db_path)

    print(f"Score: {correct}/{total} ({100 * correct // total if total else 0}%)")

    if wrong:
        print(f"\nYou took a while on {len(wrong)} card(s).")
        retry = read_input("Retry missed cards? (y/n) ").lower()
        if retry == "y":
            run_session(wrong, direction, log_path, db_path=db_path, db=db)


def main():
    parser = argparse.ArgumentParser(description="Hindi <-> English flashcards")
    parser.add_argument(
        "--path",
        default="vocab",
        help="Vocab file or directory (default: vocab/)",
    )
    parser.add_argument(
        "--list",
        help="Name of a specific list in vocab/ to drill (without .txt),",
    )
    parser.add_argument(
        "--dir",
        choices=["hi-en", "en-hi"],
        help="Direction: hi-en or en-hi (default: prompt)",
    )
    parser.add_argument(
        "--log",
        default="log.jsonl",
        help="Path to JSONL attempt log (default: log.jsonl)",
    )
    parser.add_argument(
        "--db",
        default=DEFAULT_DB_PATH,
        help="Path to JSON DB (default: flashcards-db.json)",
    )
    args = parser.parse_args()

    vocab_path = args.path
    if args.list:
        vocab_path = os.path.join(
            args.path if os.path.isdir(args.path) else "vocab",
            args.list + ".txt",
        )

    cards = load_cards(vocab_path)
    if not cards:
        print("No cards found.")
        sys.exit(1)

    direction = args.dir or prompt_direction()
    run_session(cards, direction, args.log, db_path=args.db)


if __name__ == "__main__":
    main()
