"""
Tiny JSON persistence layer for the flashcard app.

Tracks per-card, per-direction stats and user overrides so the app can:
  - accept alternate answers the user marked correct via "I was right"
  - surface weak cards for review
  - keep a lightweight history without relying on log.jsonl alone
"""

import json
import os
from pathlib import Path


DEFAULT_DB_PATH = "flashcards-db.json"


def _card_key(hindi, english):
    return f"{hindi.strip()} | {english.strip()}"


def load_db(path=DEFAULT_DB_PATH):
    """Load the JSON database, returning a structured dict."""
    if not os.path.exists(path):
        return {"version": 1, "cards": {}}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            db = json.load(fh)
        if "cards" not in db:
            db["cards"] = {}
        return db
    except (json.JSONDecodeError, OSError):
        return {"version": 1, "cards": {}}


def save_db(db, path=DEFAULT_DB_PATH):
    """Persist the database to disk."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(db, fh, ensure_ascii=False, indent=2)


def _direction_record(card, direction):
    if direction not in card:
        card[direction] = {"attempts": 0, "correct": 0, "wrong": 0, "overrides": []}
    return card[direction]


def record_attempt(db, hindi, english, direction, correct, override=None):
    """
    Record one attempt. If `override` is provided, it is stored as an accepted
    alternate answer and the attempt is counted as correct.
    """
    key = _card_key(hindi, english)
    card = db["cards"].setdefault(key, {})
    rec = _direction_record(card, direction)
    rec["attempts"] += 1
    if correct or override:
        rec["correct"] += 1
    else:
        rec["wrong"] += 1
    if override and override not in rec["overrides"]:
        rec["overrides"].append(override)


def overrides_for(db, hindi, english, direction):
    """Return the list of user-accepted overrides for a card+direction."""
    key = _card_key(hindi, english)
    card = db["cards"].get(key, {})
    rec = card.get(direction, {})
    return [normalize(o) for o in rec.get("overrides", []) if normalize(o)]


def stat_summary(db):
    """Return a printable summary from the database."""
    lines = []
    for key, card in sorted(db["cards"].items()):
        for direction in ("hi-en", "en-hi"):
            rec = card.get(direction, {})
            attempts = rec.get("attempts", 0)
            if not attempts:
                continue
            c = rec.get("correct", 0)
            w = rec.get("wrong", 0)
            label = "Hindi→Eng" if direction == "hi-en" else "Eng→Hindi"
            pct = int(100 * c / attempts) if attempts else 0
            lines.append(f"{label:<12} {c:>3}/{attempts:<3} {pct:>3}%  {key}")
    return "\n".join(lines)


def normalize(s):
    """Lightweight normalization matching the frontend/CLI logic."""
    return s.lower().replace("/", " ").strip()
