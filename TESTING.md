# Testing Guide

This document lists how to run the automated test suites plus the manual checks to perform before releasing the app.

## Automated tests

### Python backend / CLI

```bash
python3 -m unittest discover tests -v
```

Covered:
- Card loading from `vocab/`
- Text normalization and answer-variant generation
- Hindi → Hinglish transliteration
- Accepted answers for both directions
- Shuffle logic (no back-to-back duplicates)
- Stats log parsing and summary output
- DB persistence for overrides and attempt counts
- Flask API health, lists, cards, attempts, overrides

### Browser frontend core

```bash
node tests/browser.test.js
```

Covered:
- `normalize()` and `variants()`
- `transliterateHindi()`
- `hinglishVariants()` and `allAcceptedAnswers()`
- `shuffleNoRepeat()`
- Hinglish acceptance for common words

### JavaScript syntax check

```bash
python3 -c "import re; \
  text=open('flashcards.html').read(); \
  js=re.search(r'<script>(.*?)</script>', text, re.DOTALL).group(1); \
  open('/tmp/fc.js','w').write(js)" && node --check /tmp/fc.js
node --check flashcards-core.js
node --check flashcards-db.js
node --check flashcards-api.js
```

### Static smoke test (no Flask server)

```bash
python3 serve.py 8000 &
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/flashcards.html
curl -s http://localhost:8000/vocab/greetings-p1.txt | head -3
pkill -f "serve.py 8000"
```

### Flask server smoke test

```bash
pip3 install -r requirements.txt
PORT=5001 python3 server.py &
sleep 2
curl -s http://localhost:5001/api/health
curl -s http://localhost:5001/api/lists
pkill -f "PORT=5001 python3 server.py"
```

## Manual pre-release checklist

### CLI (`flashcards.py`)
- [ ] `python3 flashcards.py --dir hi-en` runs and Hindi prompts render cleanly.
- [ ] `python3 flashcards.py --list greetings-p1 --dir hi-en` drills only that list.
- [ ] Typing an English meaning marks the card correct.
- [ ] Typing a wrong answer shows the right answer and offers an override.
- [ ] Overriding a card saves the typed answer so it is accepted next time.
- [ ] `s` skips a card.
- [ ] `q` quits mid-session.
- [ ] `python3 flashcards.py --dir en-hi` runs and English prompts appear.
- [ ] On a missed set, the retry prompt appears and only replays missed cards.

### Browser (`flashcards.html`)
- [ ] Page loads past "Loading cards…" and the first card appears.
- [ ] List selector shows all entries from `vocab/lists.txt` and “All lists”.
- [ ] Selecting a single list drills only cards from that file.
- [ ] Direction switch toggles between Hindi → English and English → Hindi.
- [ ] When served from Flask, overrides persist in SQLite and are accepted on next review.
- [ ] When served statically, overrides persist in `localStorage` and are accepted on next review.
- [ ] "Check" / Enter submits an answer.
- [ ] Correct answers show green feedback with elapsed time.
- [ ] Wrong answers show the correct answer and reveal "I was right" (`O`).
- [ ] Skip (`Shift+Enter`, works while typing) and Next (`Enter`) work.
- [ ] Back button returns to the previous flashcard, restores session score/missed/stats, hides at card 1, works via `B` when not typing, and persists after refresh.
- [ ] Up/Down arrows move focus between gender → text input → Check/Skip (or Override/Next); Left/Right switch options/buttons; Enter activates focused button.
- [ ] 🔊 Listen speaks the Hindi prompt in Hindi → English (and the Hindi answer after answering in English → Hindi) via Web Speech API; hidden if unsupported.
- [ ] Done-screen shortcuts work: `R` Start over current set, `W` Whole list (for subset/custom sessions), `M` Retry missed, `F` Review flagged, `C` combined; conversation `R`/`B`/`N`.
- [ ] Timer pauses when the tab loses focus or goes hidden.
- [ ] No card appears twice in a row during a session.
- [ ] End-of-session screen shows score, per-direction bars, per-card breakdown, and a retry button.
- [ ] Hindi → English noun cards show the Noun gender MC first (input disabled until chosen); `M`/`F` shortcuts select gender and move focus to the answer input; Shift+Enter skips while typing; wrong gender marks missed with override hidden; English → Hindi and non-nouns hide it.
- [ ] Flagging cards on the end screen enables Review flagged / Review flagged + missed buttons.
- [ ] Words tab lists all words in the selected list with accuracy percentages, flags, checkboxes, seen/accuracy/mastered/failed/flagged stats; dragging/tapping words fills the Practice deck drop zone; Practice selected / Practice flagged / Mix failed + flagged work.
- [ ] Custom practice shows the Custom practice banner, ← Words returns to Words with selection intact, and Start over / direction switch keep the same selected words.
- [ ] Drag & drop match: select ≥2 words, match tiles via drag (and tap fallback), wrong drops shake/count, multi-round >6 works, done screen Play again R / Back B, and refresh restores match state.
- [ ] Conversation tab defaults to 2.2, accepts Hindi or Hinglish replies, and shows missed lines at the end.
- [ ] Finishing a conversation shows AI सुझाव (score + Hindi suggestions) from OpenRouter using the server's OPENROUTER_API_KEY.
- [ ] AI grading receives learned vocab context up to the scenario chapter (2.2 lists for 2.2 scenarios).
- [ ] Refreshing restores mode, direction, selected list, flashcard progress, and active conversation state/AI suggestions.
- [ ] Hard-refresh the browser (Cmd+Shift+R / Ctrl+F5) does not break loading.
- [ ] Mobile (iPhone/iPad): no horizontal overflow; inputs don't zoom; tap fallbacks work for Words/Match; app installs from Safari Add to Home Screen.
- [ ] PWA manifest/icons load, service worker registers (HTTPS/localhost), and app shell works offline after first load.
- [ ] Production passcode flow: with `APP_PASSCODE` set, conversation AI asks for passcode, wrong passcode re-prompts, correct passcode returns suggestions; key never appears in frontend.
- [ ] Vercel static mode: `/api/health` reports static, `/server.py` and `/tests/...` return 404, and localStorage mode works.

### Stats (`stats.py`)
- [ ] After running the CLI, `python3 stats.py` shows overall and per-direction accuracy.
- [ ] Per-card table displays Hindi → English and English → Hindi columns separately.

### Regression watchlist
- [ ] Hindi words with dependent vowels (`े`, `ा`, `ि`, etc.) transliterate correctly.
- [ ] Typing Hinglish answers like `namaste`, `chalna`, `kyaa`, `kya haal hai`, or `sab thiik hai` is accepted in English → Hindi mode.
- [ ] Browser persists overrides across refresh (Flask SQLite or localStorage fallback).
