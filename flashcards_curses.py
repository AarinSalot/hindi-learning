#!/usr/bin/env python3
"""
Curses-based Hindi <-> English flashcard drill.

Usage:
    python3 flashcards_curses.py [--path PATH] [--dir {hi-en,en-hi}]

Controls during a card:
    Enter   submit answer
    s       skip / reveal answer / advance
    o       if marked wrong, override it to "correct"
    q       quit
"""

import argparse
import curses
import os
import random
import sys

from flashcards import load_cards, normalize, accept_variants, hinglish_variants, shuffle_no_repeat


def fit_line(text, width):
    """Wrap text into lines that fit within width."""
    lines = []
    current = ""
    for word in text.split():
        if len(current) + len(word) + 1 > width:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return lines


def draw_card(screen, front, back, prompt_label, answer_text, feedback, score, total, idx,
              state="input"):
    screen.clear()
    height, width = screen.getmaxyx()

    top = 2
    left = 4
    box_w = max(40, width - 8)

    header = f"Flashcards [{idx + 1}/{total}]   Score: {score}/{total}"
    screen.addstr(top, left, header)
    screen.addstr(top + 2, left, f"{prompt_label}:")

    front_lines = fit_line(front, box_w)
    row = top + 4
    for line in front_lines:
        screen.addstr(row, left, line, curses.A_BOLD)
        row += 1

    row += 1
    screen.addstr(row, left, "-" * box_w)
    row += 2

    screen.addstr(row, left, "Your answer:")
    if state == "input":
        screen.addstr(row + 1, left, answer_text)

    if feedback:
        color = curses.color_pair(1) if feedback.startswith("✓") else curses.color_pair(2)
        fb_lines = fit_line(feedback, box_w)
        fb_row = row + 3
        for fb_line in fb_lines:
            screen.addstr(fb_row, left, fb_line, color)
            fb_row += 1

    if state != "input":
        ans_row = row + 3
        screen.addstr(ans_row, left, f"Answer: {back}", curses.A_DIM)

    footer = ("Enter=submit  s=skip" if state == "input"
              else "Enter/s=next  o=I was right  q=quit")
    screen.addstr(height - 2, left, footer)
    screen.refresh()


def run_curses(screen, cards, direction):
    cards = shuffle_no_repeat(cards)
    total = len(cards)

    def accepted(back):
        if direction == "hi-en":
            return accept_variants(back)
        answers = hinglish_variants(back)
        answers.add(normalize(back))
        return answers
    if total == 0:
        return

    curses.curs_set(1)
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_GREEN, -1)
    curses.init_pair(2, curses.COLOR_RED, -1)

    prompt_label = "Hindi" if direction == "hi-en" else "English"
    answer_label = "English" if direction == "hi-en" else "Hindi"
    score = 0
    idx = 0
    state = "input"
    answer_text = ""
    feedback = ""
    current_wrong = False
    wrong = []

    while idx < total:
        hindi, english = cards[idx]
        front, back = (hindi, english) if direction == "hi-en" else (english, hindi)

        draw_card(screen, front, back, prompt_label, answer_text, feedback, score, total,
                  idx, state=state)

        ch = screen.getch()

        if ch == ord("q"):
            break

        if state == "input":
            if ch in (curses.KEY_ENTER, 10, 13):
                if not answer_text.strip():
                    continue
                user = answer_text.strip()
                if user.lower() == "s":
                    state = "answered"
                    feedback = f"Skipped. Answer: {back}"
                    wrong.append(cards[idx])
                    current_wrong = True
                elif normalize(user) in accepted(back):
                    score += 1
                    state = "answered"
                    feedback = f"✓ Correct! ({back})"
                    current_wrong = False
                else:
                    state = "answered"
                    feedback = f"✗ Correct answer: {back}"
                    wrong.append(cards[idx])
                    current_wrong = True
            elif ch in (curses.KEY_BACKSPACE, 127, 8):
                answer_text = answer_text[:-1]
            elif ch == ord("s"):
                state = "answered"
                feedback = f"Skipped. Answer: {back}"
                wrong.append(cards[idx])
                current_wrong = True
            elif 32 <= ch <= 126 or ch >= 128:
                answer_text += chr(ch)
        else:
            if ch == ord("o") and current_wrong:
                score += 1
                feedback = f"✓ Overridden to correct. ({back})"
                if wrong and wrong[-1] == cards[idx]:
                    wrong.pop()
                current_wrong = False
                draw_card(screen, front, back, prompt_label, answer_text, feedback, score,
                          total, idx, state=state)
                curses.napms(600)
                idx += 1
                state = "input"
                answer_text = ""
                feedback = ""
                current_wrong = False
            elif ch in (curses.KEY_ENTER, 10, 13, ord("s"), ord(" ")):
                idx += 1
                state = "input"
                answer_text = ""
                feedback = ""
                current_wrong = False

    # Final screen
    screen.clear()
    height, width = screen.getmaxyx()
    left = 4
    pct = 100 * score // total if total else 0
    msg = f"Final score: {score}/{total} ({pct}%)"
    screen.addstr(height // 2 - 2, left, msg)

    if wrong:
        screen.addstr(height // 2, left,
                      f"You took a while on {len(wrong)} card(s). Want to retry them?")
        screen.addstr(height // 2 + 2, left, "y = retry missed    n = quit")
        screen.refresh()
        while True:
            ch = screen.getch()
            if ch == ord("y"):
                run_curses(screen, wrong, direction)
                return
            if ch in (ord("n"), ord("q"), curses.KEY_ENTER, 10, 13):
                break

    screen.addstr(height // 2 + 2, left, "Press any key to quit.")
    screen.refresh()
    screen.getch()


def main():
    parser = argparse.ArgumentParser(description="Hindi <-> English curses flashcards")
    parser.add_argument("--path", default="vocab", help="Vocab file or directory")
    parser.add_argument("--dir", choices=["hi-en", "en-hi"], help="hi-en or en-hi")
    args = parser.parse_args()

    cards = load_cards(args.path)
    if not cards:
        print("No cards found.")
        sys.exit(1)

    direction = args.dir or "hi-en"

    try:
        curses.wrapper(lambda screen: run_curses(screen, cards, direction))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
