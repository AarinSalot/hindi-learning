#!/usr/bin/env python3
"""
Optional Flask backend for Hindi Flashcards.

Provides SQLite persistence for:
  - vocab lists and cards
  - per-card, per-direction attempt history
  - user overrides ("I was right" answers)

Run with:
    python3 server.py

Then open http://localhost:5000/flashcards.html
"""

import json
import os
import sqlite3
import time
from pathlib import Path

from flask import Flask, g, jsonify, request, send_from_directory

from ai_feedback import FeedbackError, grade_conversation

APP_DIR = Path(__file__).parent.resolve()
VOCAB_DIR = APP_DIR / "vocab"
DATABASE = APP_DIR / "flashcards.sqlite"

app = Flask(__name__, static_folder=str(APP_DIR))


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS cards (
            id INTEGER PRIMARY KEY,
            list TEXT NOT NULL,
            hindi TEXT NOT NULL,
            english TEXT NOT NULL,
            UNIQUE(list, hindi, english)
        );

        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY,
            card_id INTEGER NOT NULL,
            direction TEXT NOT NULL,
            correct INTEGER NOT NULL DEFAULT 0,
            override TEXT,
            ts REAL NOT NULL,
            FOREIGN KEY(card_id) REFERENCES cards(id)
        );

        CREATE TABLE IF NOT EXISTS overrides (
            id INTEGER PRIMARY KEY,
            card_id INTEGER NOT NULL,
            direction TEXT NOT NULL,
            answer TEXT NOT NULL,
            ts REAL NOT NULL,
            FOREIGN KEY(card_id) REFERENCES cards(id),
            UNIQUE(card_id, direction, answer)
        );
        """
    )

    existing = {row[0] for row in db.execute("SELECT list || '|' || hindi || '|' || english FROM cards")}

    lists_txt = VOCAB_DIR / "lists.txt"
    if lists_txt.exists():
        list_files = [l.strip() for l in lists_txt.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    else:
        list_files = sorted(VOCAB_DIR.glob("*.txt"))

    # Remove cards (and their history) for vocab lists that no longer exist.
    valid_lists = {Path(f).stem for f in list_files}
    if valid_lists:
        placeholders = ",".join("?" for _ in valid_lists)
        stale_ids = [
            row[0]
            for row in db.execute(
                f"SELECT id FROM cards WHERE list NOT IN ({placeholders})",
                tuple(valid_lists),
            ).fetchall()
        ]
        for card_id in stale_ids:
            db.execute("DELETE FROM attempts WHERE card_id = ?", (card_id,))
            db.execute("DELETE FROM overrides WHERE card_id = ?", (card_id,))
        db.execute(
            f"DELETE FROM cards WHERE list NOT IN ({placeholders})",
            tuple(valid_lists),
        )

    for filename in list_files:
        list_name = Path(filename).stem
        with open(VOCAB_DIR / filename if not Path(filename).is_absolute() else filename, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split("|", 1)
                if len(parts) != 2:
                    continue
                hindi, english = parts[0].strip(), parts[1].strip()
                key = f"{list_name}|{hindi}|{english}"
                if key in existing:
                    continue
                db.execute(
                    "INSERT INTO cards (list, hindi, english) VALUES (?, ?, ?)",
                    (list_name, hindi, english),
                )
                existing.add(key)
    db.commit()
    db.close()


@app.route("/")
def index():
    return send_from_directory(APP_DIR, "flashcards.html")


@app.route("/<path:path>")
def static_files(path):
    return send_from_directory(APP_DIR, path)


@app.route("/api/health")
def health():
    return jsonify({"ok": True})


@app.route("/api/conversation-feedback", methods=["POST"])
def conversation_feedback():
    data = request.get_json(force=True, silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "invalid_request"}), 400
    try:
        feedback = grade_conversation(
            data.get("transcript"),
            data.get("scenario"),
            api_key=data.get("apiKey"),
        )
    except FeedbackError as exc:
        if exc.code in ("invalid_request", "empty_transcript"):
            status = 400
        elif exc.code == "missing_api_key":
            status = 500
        else:
            status = 502
        return jsonify({"ok": False, "error": exc.code}), status
    except Exception:
        return jsonify({"ok": False, "error": "server_error"}), 500
    return jsonify({"ok": True, "feedback": feedback})


@app.route("/api/lists")
def lists():
    db = get_db()
    rows = db.execute("SELECT DISTINCT list FROM cards ORDER BY list").fetchall()
    return jsonify([row["list"] for row in rows])


@app.route("/api/cards")
def cards():
    db = get_db()
    list_name = request.args.get("list", "")
    if list_name:
        rows = db.execute(
            "SELECT hindi, english FROM cards WHERE list = ? ORDER BY id",
            (list_name,),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT hindi, english FROM cards WHERE list != 'all-words' ORDER BY id"
        ).fetchall()
    return jsonify([[row["hindi"], row["english"]] for row in rows])


@app.route("/api/override", methods=["POST"])
def add_override():
    data = request.get_json(force=True)
    hindi = data.get("hindi", "").strip()
    english = data.get("english", "").strip()
    direction = data.get("direction", "").strip()
    answer = data.get("answer", "").strip()
    if not (hindi and english and direction and answer):
        return jsonify({"error": "missing fields"}), 400

    db = get_db()
    row = db.execute(
        "SELECT id FROM cards WHERE hindi = ? AND english = ?",
        (hindi, english),
    ).fetchone()
    if not row:
        return jsonify({"error": "card not found"}), 404

    card_id = row["id"]
    db.execute(
        "INSERT OR IGNORE INTO overrides (card_id, direction, answer, ts) VALUES (?, ?, ?, ?)",
        (card_id, direction, answer, time.time()),
    )
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/overrides")
def get_overrides():
    hindi = request.args.get("hindi", "").strip()
    english = request.args.get("english", "").strip()
    direction = request.args.get("direction", "").strip()
    if not (hindi and english and direction):
        return jsonify([])

    db = get_db()
    row = db.execute(
        "SELECT id FROM cards WHERE hindi = ? AND english = ?",
        (hindi, english),
    ).fetchone()
    if not row:
        return jsonify([])

    answers = db.execute(
        "SELECT DISTINCT answer FROM overrides WHERE card_id = ? AND direction = ?",
        (row["id"], direction),
    ).fetchall()
    return jsonify([r["answer"] for r in answers])


@app.route("/api/attempt", methods=["POST"])
def record_attempt():
    data = request.get_json(force=True)
    hindi = data.get("hindi", "").strip()
    english = data.get("english", "").strip()
    direction = data.get("direction", "").strip()
    correct = bool(data.get("correct", False))
    override = data.get("override", "").strip()

    if not (hindi and english and direction):
        return jsonify({"error": "missing fields"}), 400

    db = get_db()
    row = db.execute(
        "SELECT id FROM cards WHERE hindi = ? AND english = ?",
        (hindi, english),
    ).fetchone()
    if not row:
        return jsonify({"error": "card not found"}), 404

    card_id = row["id"]
    db.execute(
        "INSERT INTO attempts (card_id, direction, correct, override, ts) VALUES (?, ?, ?, ?, ?)",
        (card_id, direction, int(correct), override, time.time()),
    )
    if override:
        db.execute(
            "INSERT OR IGNORE INTO overrides (card_id, direction, answer, ts) VALUES (?, ?, ?, ?)",
            (card_id, direction, override, time.time()),
        )
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/stats")
def stats():
    db = get_db()
    rows = db.execute(
        """
        SELECT c.hindi, c.english, a.direction,
               SUM(a.correct) as correct,
               COUNT(*) as total
        FROM attempts a
        JOIN cards c ON c.id = a.card_id
        GROUP BY c.hindi, c.english, a.direction
        ORDER BY c.hindi, c.english, a.direction
        """
    ).fetchall()
    return jsonify(
        [
            {
                "hindi": r["hindi"],
                "english": r["english"],
                "dir": r["direction"],
                "correct": r["correct"],
                "total": r["total"],
            }
            for r in rows
        ]
    )


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
