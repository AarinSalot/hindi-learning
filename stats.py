#!/usr/bin/env python3
"""
Simple stats calculator for flashcard sessions.

Reads a JSONL log of attempts and shows per-card accuracy
plus an overall summary.

Stats format (one JSON object per line):
    {"hindi": "नमस्ते", "english": "Hello", "dir": "hi-en", "correct": true, "ts": 1703...}
"""

import argparse
import json
import sys
from collections import defaultdict


def load_log(path):
    attempts = []
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    attempts.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        pass
    return attempts


def summarize(attempts):
    total = len(attempts)
    total_correct = sum(1 for a in attempts if a.get("correct"))
    print(f"\n{'─' * 58}")
    print(f"  Overall accuracy: {pct(total_correct, total):.1f}% ({total_correct}/{total})")
    print(f"{'─' * 58}")

    by_dir = defaultdict(lambda: {"correct": 0, "wrong": 0})
    for a in attempts:
        d = a.get("dir", "unknown")
        if a.get("correct"):
            by_dir[d]["correct"] += 1
        else:
            by_dir[d]["wrong"] += 1

    print("\n  By direction:")
    for d in ("hi-en", "en-hi"):
        c, w = by_dir[d]["correct"], by_dir[d]["wrong"]
        t = c + w
        if t:
            label = "Hindi → English" if d == "hi-en" else "English → Hindi"
            bar = bar_for_pct(pct(c, t))
            print(f"    {label:<18} {bar}  {pct(c, t):>5.1f}%")

    by_card = defaultdict(lambda: {"total": {"correct": 0, "wrong": 0},
                                   "hi-en": {"correct": 0, "wrong": 0},
                                   "en-hi": {"correct": 0, "wrong": 0}})
    for a in attempts:
        key = a.get("hindi") + " | " + a.get("english")
        d = a.get("dir", "unknown")
        if a.get("correct"):
            by_card[key]["total"]["correct"] += 1
            if d in by_card[key]:
                by_card[key][d]["correct"] += 1
        else:
            by_card[key]["total"]["wrong"] += 1
            if d in by_card[key]:
                by_card[key][d]["wrong"] += 1

    print("\n  Per card:")
    print(f"    {'Card':<36} {'H→E':>7} {'E→H':>7} {'Total':>8}")
    print(f"    {'─' * 36} {'─' * 7} {'─' * 7} {'─' * 8}")
    for card, counts in sorted(by_card.items(), key=lambda kv: kv[0]):
        total_c = counts["total"]["correct"]
        total_w = counts["total"]["wrong"]
        hi_c, hi_w = counts["hi-en"]["correct"], counts["hi-en"]["wrong"]
        en_c, en_w = counts["en-hi"]["correct"], counts["en-hi"]["wrong"]
        total_pct = pct(total_c, total_c + total_w)
        print(f"    {card:<36} {fmt(hi_c, hi_w):>7} {fmt(en_c, en_w):>7} {total_pct:>7.1f}%")

    print()


def fmt(correct, wrong):
    total = correct + wrong
    if total == 0:
        return "─"
    return f"{pct(correct, total):.0f}%"


def bar_for_pct(value):
    width = 20
    filled = int(round(value / 100 * width))
    filled = max(0, min(width, filled))
    color = "\033[32m" if value >= 80 else "\033[33m" if value >= 50 else "\033[31m"
    reset = "\033[0m"
    return color + "█" * filled + "░" * (width - filled) + reset


def pct(part, whole):
    return (100 * part / whole) if whole else 0


def main():
    parser = argparse.ArgumentParser(description="Flashcard stats calculator")
    parser.add_argument("path", default="log.jsonl", nargs="?", help="Path to JSONL log")
    args = parser.parse_args()

    attempts = load_log(args.path)
    if not attempts:
        print("No attempts logged yet.")
        sys.exit(0)

    summarize(attempts)


if __name__ == "__main__":
    main()
