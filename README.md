# Hindi Flashcards

Simple Hindi ↔ English flashcard drill. No Hinglish / transliteration—just real Hindi in Devanagari and real English meanings. When typing English → Hindi answers, romanized Hinglish spellings are accepted (e.g. `namaste`, `chalna`, `sab thiik hai`).

## Language principle

Build and extend features **Hindi-first**. Do not include English translations or rely on English in new features—especially conversation practice—unless the feature is specifically teaching the meaning of a word or phrase.

- Flashcard meanings and the Hindi → English direction are the exception: there, English is what's being taught or tested.
- Conversation content and UI stay in Hindi: no English translation lines, English hints, or English feedback inside conversations.
- Learners can still type **Hinglish** (romanized Hindi) as an accepted input spelling in English → Hindi and conversation practice. Hinglish is a typing convenience for Hindi, not English content.
- Scenario titles, descriptions, prompts, replies, hints, and review summaries in conversations should be in Hindi (Devanagari).

## Quick start

```bash
# Hindi -> English
python3 flashcards.py --dir hi-en

# English -> Hindi
python3 flashcards.py --dir en-hi

# Drill a specific list
python3 flashcards.py --list greetings-p1 --dir hi-en

# Or be prompted for direction
python3 flashcards.py
```

During a drill, type your answer and press Enter.

- `Enter` — submit / next
- `s` — skip the current card
- `o` — “I was right” (override a wrong answer)
- `q` — quit

At the end of a round you can retry any cards you missed.

## Local database

The CLI uses `flashcards-db.json` to remember:

- how many times each card has been answered right/wrong
- your overrides (so a typed answer you marked correct is accepted automatically next time)

This means if you override a card as correct, the CLI learns your preferred spelling.

## Browser with Flask backend (optional)

For persistent cross-device learning in the browser, run the Flask server:

```bash
pip3 install -r requirements.txt
python3 server.py
```

Then open http://localhost:5000/flashcards.html (use `PORT=5001` if 5000 is taken, e.g. by AirPlay on macOS).

The server:
- seeds a SQLite database from `vocab/lists.txt`
- records attempts and overrides
- serves the static HTML/JS files

If the server is not running, the browser falls back to loading `vocab/` files directly and uses `localStorage` instead. Offline actions are queued and synced when the server comes back.

For plain static hosting with no browser caching (recommended for local use), run:

```bash
python3 serve.py 8000
```

Then open http://localhost:8000/flashcards.html.

### Words menu

The **Words** tab shows every word in the currently selected vocab list ("All lists" is deduplicated) with its saved accuracy percentage (`—` until attempted) and flag button, plus a summary panel of words **seen** (`seen/total`), overall **accuracy**, **mastered** (≥80%), **failed** (wrong at least once), **flagged**, and a seen-progress bar. Drag words into the **Practice deck** drop zone (or tap a word / use its checkbox) to build a practice set; selected words appear as removable chips. Toolbar options **Select all**, **Select failed**, **Select flagged**, and **Clear** also work, then press **Practice selected (n)** to start a fresh flashcard session containing only that mixed set (or **Practice flagged (n)** to drill flagged words). The **Mix failed + flagged** button switches the Words view into a cross-vocabulary pool containing every word answered wrong at least once or flagged; filter/select any combination there and practice only that mix. Percentages come from server `/api/stats` when Flask is running, or from the local `localStorage` DB fallback otherwise.

While drilling a custom set from Words, a banner shows **Custom practice · n words** with a **← Words** button; Start over (`R`) and direction switches keep the same custom words, and your selection is still there when you return.

**Drag & drop match** is a real matching exercise: select at least 2 words (in the list or **Mix failed + flagged**) and click **Drag & drop match (n)**. Draggable word tiles appear above their shuffled meanings; drag each tile onto the correct meaning (or tap a tile, then tap its meaning on touch). Correct pairs lock green, wrong drops shake and count as mistakes; sets larger than 6 words are split into rounds. Directions follow the Hindi → English / English → Hindi switch, and each drop updates saved accuracy stats. The finish screen shows accuracy with **Play again (`R`)** and **Back to Words (`B`)**; match progress persists across refresh.

### Noun gender quiz (Hindi → English)

In **Hindi → English** mode, noun cards tagged with gender (`(m.)`/`(f.)` or `(n.m.)`/`(n.f.)`) ask for gender first: the text input starts disabled with placeholder “Choose gender first” and the gender buttons show **`M`** / **`F`** shortcut hints. Choose via click, focus + Enter/Space, or press `M`/`F`; focus then jumps automatically into the answer input, so the flow is gender → type → Enter. Selecting the wrong gender counts the card as missed and shows the correct gender (the "I was right" override is hidden for gender-only misses). Correct answers show the gender in the feedback. Nouns with ambiguous/untagged gender and the English → Hindi direction don't show the gender question.

In flashcards, **← Back (`B`)** returns to the previous card and resets the session score/stats for that card so you can re-answer it (history persists across refresh). A **🔊 Listen** button speaks the Hindi word using the browser’s built-in Web Speech API (`hi-IN`, no API key); in English → Hindi it appears after you answer so it doesn’t give away the Hindi. On iPhone/iPad, if it is silent, download a Hindi voice in **Settings → Accessibility → Spoken Content → Voices → Hindi**.

Browser flashcard shortcuts: **`Shift+Enter`** skips the current card while typing (button hint `Shift+↵`; `Esc` also still works as a fallback), `O` overrides when wrong, `Enter` submits/advances. On keyboard, **`↑`/`↓`** move focus between the gender row, the answer input, and the action buttons (Check / Skip / Override / Next); **`←`/`→`** switch between Masculine/Feminine or between action buttons; **`Enter`** activates the focused button. Conversation skip uses `Shift+Enter` too.

At the end of a browser session, each card in the per-card list has a flag button (⚑). Flagged cards are saved in `localStorage` and you can start another round with **Review flagged**, **Retry missed**, or **Review flagged + missed**. End-screen buttons also have keyboard shortcuts: `R` Start over (current set), `W` Whole list (full selected list, shown when you practiced a subset), `M` Retry missed, `F` Review flagged, `C` Review flagged + missed (conversation done: `R` restart, `B` previous question, `N` next scenario).

## Conversation simulator

The browser has a **Conversation** tab (switch from *Flashcards* in the header). The app asks a beginner Hindi question and you reply in Devanagari or Hinglish (e.g. `main theek hoon`, `mera naam Rahul hai`). It replies, asks follow-ups, and shows missed lines at the end—all in Hindi, with no English translations. Use **पीछे** (or `B`) to go back to the previous question and re-answer; after finishing, **पिछला प्रश्न** reopens the last question.

The scenarios cover textbook section **2.2** (matching the `greetings-p1` / `introductions-p1` lists): **अभिवादन और परिचय**, **नए मित्र से मुलाकात**, **दोस्त से बातचीत**, **कक्षा में पहला दिन**, and **यह लड़का कौन है?** — plus three formal **2.4** conversations based on the textbook’s Formal Conversations page: **अध्यापक जी से बातचीत**, **औपचारिक परिचय**, and **औपचारिक विदाई**. All 2.4 lines use formal आप/जी/धन्यवाद forms (validated with the LLM). Use the scenario dropdown to switch dialogues; more chapters can be added in `conversation-data.js`.

### AI suggestions at the end

When a conversation finishes, the app sends the transcript to a local server endpoint (`/api/conversation-feedback`), which calls OpenRouter for grading and returns Hindi-only feedback: a score, a short summary, and specific line-by-line corrections. The API key stays on the server and is never exposed to the browser.

- Key: `OPENROUTER_API_KEY` environment variable (required server-side; read by both `serve.py` and `server.py`).
- Model: `deepseek/deepseek-v4.1-flash-1214` by default; override with `OPENROUTER_MODEL`.
- Example: `OPENROUTER_API_KEY=sk-or-... python3 serve.py 8000` (or export it in your shell before starting the server).
- If the key is missing or OpenRouter fails, the end screen shows a Hindi error with a retry button.

How grading works: `ai_feedback.py` builds a Hindi-only teacher prompt including each question, the suggested answer, and the learner's answer (including skipped lines). It also loads the **learned vocabulary context** for the scenario's textbook chapter (all vocab lists up to that chapter—e.g. for 2.2: `greetings-p1` and `introductions-p1`) and tells the model to base corrections and suggestions only on those learned words/patterns. Open-ended answers are evaluated for appropriateness and Hindi quality instead of automatically counting as correct; the end screen shows completion (answered/total) locally and the AI score/suggestions below it.

### State persistence

The app saves your last state in `localStorage` (`hindi-flashcards-state-v1`): current mode (Flashcards/Conversation), direction, selected vocab list, selected conversation scenario, active flashcard session (deck, index, score, missed cards, stats), and active conversation (chat transcript, answers, missed lines, AI feedback). Refreshing the page restores where you left off; card flags are stored separately in `hindi-flashcards-flags`.

## Stats

The CLI logs every attempt to `log.jsonl` so you can calculate per-card accuracy.
Results are split by conversion type (`Hindi → English` vs `English → Hindi`).

```bash
python3 stats.py
```

You can also point to a custom log file:

```bash
python3 stats.py my-log.jsonl
```

## Vocab lists

The repo includes lists from *Basic Hindi* (MSU Open Books), chapters 2.2 through 8.8
(43 lists, ~700 cards, including `all-words` — a deduplicated complete vocabulary
list of all 677 cards). Pick one from the dropdown, or use “All lists” to drill
the original lists together (`all-words` is excluded from “All lists” so cards
are not duplicated). See `vocab/lists.txt` for the full list.

### Adding vocab lists

Drop a plain text file into `vocab/` with one card per line:

```text
नमस्ते | Hello
पानी | Water
चलना | to walk / to go
```

- Left side = Hindi (Devanagari)
- Right side = English meaning
- `|` is the separator
- Lines starting with `#` or blank lines are ignored

Add the file name to `vocab/lists.txt` so the browser picker shows it.

You can also point to a single file:

```bash
python3 flashcards.py --path vocab/food.txt --dir hi-en
```

Or choose a list by name:

```bash
python3 flashcards.py --list greetings-p1 --dir hi-en
```

## Deploy to Vercel (free) — usable from iPhone, iPad, anywhere

**Recommended host:** [Vercel](https://vercel.com) (Hobby plan is free for personal use). The repo is already structured for it: `server.py` is a Flask app, `vercel.json` configures the function, `.python-version` pins Python 3.12, and `requirements.txt` installs Flask. Vercel serves the site over HTTPS and runs the Flask app as a serverless function, including the `/api/conversation-feedback` OpenRouter proxy. No API key ever reaches the browser.

### Steps

1. **Create a Vercel account** (free Hobby) at https://vercel.com and sign in with GitHub.
2. **Import your repo**: Vercel Dashboard → Add New → Project → import `AarinSalot/hindi-learning`. Framework Preset should auto-detect **Flask**; leave build/install settings at default.
3. **Create a dedicated OpenRouter key** at https://openrouter.ai/keys:
   - Create a new key just for this app (don't reuse your main key).
   - Give it a **credit/spend limit** (e.g. $5) so abuse can't run up charges.
4. **Set server-side Environment Variables** in Vercel (Project → Settings → Environment Variables → Production, Preview, Development):
   - `OPENROUTER_API_KEY` = your new dedicated OpenRouter key
   - `OPENROUTER_MODEL` = `deepseek/deepseek-v4.1-flash-1214`
   - `APP_PASSCODE` = a long random passphrase (generate with `openssl rand -base64 24` or a password manager)
   - Do **not** put any of these in the repo or frontend; `.env*` files are gitignored.
5. **Deploy** and open `https://<your-project>.vercel.app/flashcards.html`.
6. **Install on iPhone / iPad:** open the URL in **Safari** → Share → **Add to Home Screen**. It launches full-screen with its own icon; safe areas/notches are handled; text inputs use 16px font to avoid iOS zoom; all drag-and-drop features have tap fallbacks for touch. On first AI suggestion request, each device asks once for `APP_PASSCODE` and stores it locally.
7. **Offline:** after the first load, the service worker (`sw.js`) caches the app shell and vocab files network-first, so flashcards/Words/matching keep working offline. AI suggestions need internet.

### Ongoing development / deployments

Keep working in this repo and deploy updates to the same linked Vercel project (do not create a new project or host):

```bash
npx vercel@latest --prod --yes
```

The production URL stays `https://hindi-learning-xi.vercel.app/flashcards.html` and the environment variables (`OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `APP_PASSCODE`) live in the Vercel project. `.vercel/project.json` and `.env.local` are gitignored. If pushing from a different machine, make sure the Git commit author email matches the Vercel account (CLI production deploys require the team owner's commit author on Hobby).

### CLI deploy alternative

```bash
npm i -g vercel
vercel login
vercel env add OPENROUTER_API_KEY production
vercel env add OPENROUTER_MODEL production
vercel env add APP_PASSCODE production
vercel --prod
```

### What runs where on Vercel

- On Vercel (`VERCEL=1`), `/api/health` reports `{"ok": false, "mode": "static"}`, so the browser uses the static vocab files and keeps stats, flags, selected practice sets, and conversation progress in `localStorage` on each device.
- The Flask app serves only the whitelisted frontend files (`flashcards.html`, JS, `manifest.webmanifest`, `sw.js`, `icons/*`, `vocab/*.txt`); server code, tests, and data files return 404.
- `/api/conversation-feedback` proxies to OpenRouter using the server-side environment variables and the learned-vocab prompt context.
- **Note:** stats/flags/overrides are per-device (`localStorage`) in static/Vercel mode. If you later want phone + iPad + desktop to sync progress, add a hosted database (e.g. Supabase/Turso/Neon) or deploy a persistent Flask host instead.

### Security checklist (already wired in)

- OpenRouter key lives only in server env vars; the HTTP handlers no longer accept a key from the browser.
- `APP_PASSCODE` gates `/api/conversation-feedback` with constant-time comparison; the browser sends it via `X-App-Passcode` header and stores it only in `localStorage`. On Vercel the endpoint **fails closed** if `APP_PASSCODE` is missing (returns 503) so the AI key cannot be used without the passcode.
- Feedback requests are capped to 200 KB / 30 transcript turns, per-IP best-effort rate limited (20 requests / 10 min), and return 401/429 JSON on rejection.
- Not search-engine indexed: `robots.txt` disallows all crawling, `X-Robots-Tag: noindex, nofollow, noarchive` is sent on every response, and `flashcards.html` has a noindex meta tag.
- Security headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, restrictive `Permissions-Policy`, and HSTS over HTTPS; API responses are `Cache-Control: no-store`.
- Static file allowlist + Flask `static_folder=None` prevents serving Python source, tests, SQLite, logs, or env files.
- Vercel terminates HTTPS automatically; keep the OpenRouter key spend cap set as a second layer.

## Development & testing

Run the automated test suites:

```bash
# Python tests
python3 -m unittest discover tests -v

# Browser core tests
node tests/browser.test.js
```

See [TESTING.md](TESTING.md) for the full manual pre-release checklist.
