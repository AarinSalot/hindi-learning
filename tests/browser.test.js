const assert = require("assert");
const {
  normalize,
  variants,
  transliterateHindi,
  hinglishVariants,
  allAcceptedAnswers,
  shuffleNoRepeat,
} = require("../flashcards-core.js");

function has(set, value) {
  return set.has(value);
}

console.log("Running frontend core tests...\n");

// normalize
assert.strictEqual(normalize("Hello."), "hello");
assert.strictEqual(normalize("to Go / to Walk"), "to go  to walk");

// variants
let vs = variants("to meet / to see (v.)");
assert.ok(has(vs, "to meet"));
assert.ok(has(vs, "to see"));
assert.ok(has(vs, "meet"));
assert.ok(has(vs, "see"));
assert.ok(!has(vs, "v"));

// transliteration
assert.strictEqual(transliterateHindi("नमस्ते"), "namaste");
assert.strictEqual(transliterateHindi("क्या"), "kyaa");
assert.ok(transliterateHindi("सब ठीक है").includes("sab"));
assert.ok(transliterateHindi("सब ठीक है").includes("theek"));
assert.ok(transliterateHindi("सब ठीक है").includes("hai"));
assert.strictEqual(transliterateHindi("फिर"), "phir");
assert.ok(hinglishVariants("फिर").has("phira"));
assert.strictEqual(transliterateHindi("मिलना"), "milanaa");
assert.ok(hinglishVariants("मिलना").has("milana"));
assert.ok(hinglishVariants("मिलना").has("milna"));
assert.ok(hinglishVariants("सब ठीक है").has("sab thiik hai"));
assert.ok(hinglishVariants("चलना").has("chalna"));

// Hinglish variants accept common relaxations
vs = hinglishVariants("नमस्ते");
assert.ok(has(vs, "namaste"));

// English → Hindi should accept typed Hinglish or Devanagari
vs = allAcceptedAnswers(["नमस्ते", "Hello"], "en-hi");
assert.ok(has(vs, "namaste"));
assert.ok(has(vs, normalize("नमस्ते")));

// Hindi → English should accept only English meanings, not Hinglish
vs = allAcceptedAnswers(["नमस्ते", "Hello"], "hi-en");
assert.ok(has(vs, "hello"));
assert.ok(!has(vs, "namaste"));

vs = allAcceptedAnswers(["सब ठीक है", "All is well"], "en-hi");
assert.ok(has(vs, normalize("सब ठीक है")));
assert.ok(has(vs, transliterateHindi("सब ठीक है")));

// Common typed Hinglish variants
assert.ok(hinglishVariants("लड़का").has("ladkaa"));
assert.ok(hinglishVariants("लड़का").has("ladka"));
assert.ok(hinglishVariants("लड़का").has("larakaa"));
assert.ok(hinglishVariants("सड़क").has("sadak"));
assert.ok(hinglishVariants("दरवाज़ा").has("darwaza"));
assert.ok(hinglishVariants("दरवाज़ा").has("darwaaza"));
assert.ok(hinglishVariants("राजनीति शास्त्र").has("raajniiti shastr"));
assert.ok(hinglishVariants("राजनीति शास्त्र").has("rajniti shastr"));
assert.ok(hinglishVariants("कमरा").has("kamra"));
assert.ok(hinglishVariants("कहाँ").has("kahoon"));
assert.ok(hinglishVariants("कहाँ").has("kahan"));
assert.ok(hinglishVariants("आपका").has("aapka"));
assert.ok(hinglishVariants("छह").has("chhah"));
assert.ok(hinglishVariants("छह").has("chah"));
assert.ok(hinglishVariants("शून्य").has("shuunya"));
assert.ok(hinglishVariants("शून्य").has("shunya"));

// shuffleNoRepeat should never place identical cards next to each other
const cards = [
  ["a", "1"],
  ["a", "1"],
  ["b", "2"],
  ["b", "2"],
  ["c", "3"],
];
const shuffled = shuffleNoRepeat(cards);
for (let i = 0; i < shuffled.length - 1; i++) {
  assert.notDeepStrictEqual(shuffled[i], shuffled[i + 1]);
}

// End-of-session flag/review controls should exist in the browser UI
const fs = require("fs");
const path = require("path");
const html = fs.readFileSync(path.join(__dirname, "..", "flashcards.html"), "utf8");
assert.ok(html.includes("card-flag"));
assert.ok(html.includes("Review flagged"));
assert.ok(html.includes("Retry missed"));
assert.ok(html.includes("Review flagged + missed"));

// Conversation simulator
const scenarios = require("../conversation-data.js");
assert.ok(Array.isArray(scenarios) && scenarios.length > 0);
assert.strictEqual(scenarios[0].chapter, "2.2");
assert.ok(scenarios[0].turns.length >= 4);
assert.ok(scenarios.length >= 8, "expected 2.2 and 2.4 conversation scenarios");
for (const sc of scenarios) assert.ok(["2.2", "2.4"].includes(sc.chapter), `unexpected chapter: ${sc.chapter}`);

// 2.4 formal scenarios: formal register only (no तुम/तू forms) — verified by LLM
const formalScenarios = scenarios.filter((sc) => sc.chapter === "2.4");
assert.ok(formalScenarios.length >= 3, "expected at least 3 formal 2.4 scenarios");
const informalPattern = /तुम|तू|तेरा|तेरी|तुम्हारा|तुम्हारी|तुम्हें|तुझे/;
for (const sc of formalScenarios) {
  let formalMarkers = 0;
  for (const t of sc.turns) {
    for (const text of [t.bot, t.expected, t.reply, ...(t.accepted || [])]) {
      if (typeof text !== "string") continue;
      if (!/[\u0900-\u097F]/.test(text)) continue;
      assert.ok(!informalPattern.test(text), `informal pronoun in formal scenario ${sc.id}: ${text}`);
      if (/आप|जी|धन्यवाद|फिर मिलेंगे|नमस्ते/.test(text)) formalMarkers++;
    }
  }
  assert.ok(formalMarkers > 0, `formal markers missing in ${sc.id}`);
}
assert.ok(html.includes("conversation-data.js"));
assert.ok(html.includes("id=\"mode-switch\""));
assert.ok(html.includes("id=\"conversation\""));
assert.ok(html.includes("id=\"conv-ai\""));
assert.ok(html.includes("id=\"conv-back\""));
assert.ok(html.includes("goBackConversation"));
assert.ok(html.includes("appendShortcutHint"));
assert.ok(html.includes("data-shortcut"));
assert.ok(html.includes('data-mode="words"'));
assert.ok(html.includes('id="words"'));
assert.ok(html.includes('id="words-list"'));
assert.ok(html.includes("practiceCardList"));
assert.ok(html.includes("renderWordsView"));
assert.ok(html.includes("words-stats-panel"));
assert.ok(html.includes("updateWordsStats"));
assert.ok(html.includes('id="words-mix-toggle"'));
assert.ok(html.includes('id="words-select-failed"'));
assert.ok(html.includes("words-stat-failed"));
assert.ok(html.includes("loadAllWordsCards"));
assert.ok(html.includes('id="words-dropzone"'));
assert.ok(html.includes("renderWordChips"));
assert.ok(html.includes('draggable = true'));
assert.ok(html.includes('id="custom-banner"'));
assert.ok(html.includes('id="custom-back"'));
assert.ok(html.includes("updateCustomBanner"));
assert.ok(html.includes("sessionBase"));
assert.ok(html.includes('id="words-match-selected"'));
assert.ok(html.includes('id="match"'));
assert.ok(html.includes("Drag & drop match"));
assert.ok(html.includes("startMatch"));
assert.ok(html.includes("attemptMatch"));
assert.ok(html.includes("Whole list"));
assert.ok(html.includes('id="gender-panel"'));
assert.ok(html.includes("cardGender"));
assert.ok(html.includes("markGenderResult"));
assert.ok(html.includes("Choose gender"));
assert.ok(html.includes("selectGender"));
assert.ok(html.includes("Esc"));
assert.ok(html.includes("Shift+↵"));
assert.ok(html.includes("manifest.webmanifest"));
assert.ok(html.includes('name="robots" content="noindex, nofollow, noarchive"'));
assert.ok(html.includes("serviceWorker"));
assert.ok(html.includes("renderPasscodePrompt"));
assert.ok(html.includes("X-App-Passcode"));
assert.ok(html.includes("handleQuizArrowKeys"));
assert.ok(html.includes("quizFocusRows"));
assert.ok(html.includes('id="prompt-speak"'));
assert.ok(html.includes("speakHindi"));
assert.ok(html.includes('id="feedback-speak"'));
assert.ok(html.includes('id="flash-back"'));
assert.ok(html.includes("goBackFlashCard"));
assert.ok(html.includes("/api/conversation-feedback"));
assert.ok(html.includes("AI सुझाव"));
assert.ok(html.includes("hindi-flashcards-state-v1"));
assert.ok(html.includes("restoreConversation"));
assert.ok(html.includes("restoreAfterLoad"));

function convSet(turn) {
  const set = new Set();
  const add = (phrase) => {
    if (!phrase) return;
    const n = normalize(phrase);
    if (n) set.add(n);
    if (/[\u0900-\u097F]/.test(phrase)) hinglishVariants(phrase).forEach((v) => set.add(v));
  };
  (turn.accepted || []).forEach(add);
  if (turn.expected) add(turn.expected);
  return set;
}

// Conversation content is Hindi-only: no English translation fields or prompts
for (const sc of scenarios) {
  assert.ok(/[\u0900-\u097F]/.test(sc.title), `scenario title should be Hindi: ${sc.title}`);
  assert.ok(/[\u0900-\u097F]/.test(sc.description), `scenario description should be Hindi: ${sc.description}`);
  for (const t of sc.turns) {
    assert.strictEqual(typeof t.bot, "string");
    assert.ok(/[\u0900-\u097F]/.test(t.bot), `bot prompt should be Hindi: ${t.bot}`);
    assert.ok(!("en" in t), "turn should not have English translations");
    if (t.expected) assert.strictEqual(typeof t.expected, "string");
    if (t.reply) assert.strictEqual(typeof t.reply, "string");
    if (t.accepted) {
      assert.ok(!t.accepted.includes("thank you"));
      assert.ok(!t.accepted.includes("thanks"));
    }
  }
}

const greetings = scenarios[0];
const howAreYou = greetings.turns.find((t) => t.bot === "आप कैसे हैं?");
const howSet = convSet(howAreYou);
for (const answer of ["main theek hoon", "main thik hu", "मैं ठीक हूँ", "sab theek hai"]) {
  assert.ok(howSet.has(normalize(answer)), `expected to accept: ${answer}`);
}
assert.ok(!howSet.has(normalize("pizza")));

const niceToMeet = greetings.turns.find((t) => t.bot === "आप से मिलकर ख़ुशी हुई।");
const niceSet = convSet(niceToMeet);
for (const answer of ["mujhe bhi", "dhanyavaad", "फिर मिलेंगे"]) {
  assert.ok(niceSet.has(normalize(answer)), `expected to accept: ${answer}`);
}

// New 2.2 variations should accept typical learner answers
const majorTurn = scenarios.find((s) => s.id === "2.2-first-day-class").turns.find((t) => t.bot === "आपका मेजर क्या है?");
const majorSet = convSet(majorTurn);
for (const answer of ["mera major angrezi hai", "मेरा मेजर राजनीति शास्त्र है", "अर्थ शास्त्र"]) {
  assert.ok(majorSet.has(normalize(answer)), `expected major answer: ${answer}`);
}
const friendlyTurn = scenarios.find((s) => s.id === "2.2-friendly-chat").turns.find((t) => t.bot === "नमस्ते! क्या हाल है?");
assert.ok(convSet(friendlyTurn).has(normalize("sab theek hai")));

// Second-to-last scenario: learner writes "आप से मिलकर ख़ुशी हुई"
const byeTurn = scenarios.find((s) => s.id === "2.2-first-day-class").turns.find((t) => t.bot === "अब मैं चलती हूँ।");
const byeSet = convSet(byeTurn);
for (const answer of ["आप से मिलकर ख़ुशी हुई", "आपसे मिलकर खुशी हुई", "aap se milkar khushi hui"]) {
  assert.ok(byeSet.has(normalize(answer)), `expected to accept: ${answer}`);
}

// Local-stats fallback for the Words menu
(async () => {
  const store = {};
  global.localStorage = {
    getItem: (k) => (k in store ? store[k] : null),
    setItem: (k, v) => { store[k] = String(v); },
  };
  require("../flashcards-db.js");
  require("../flashcards-api.js");
  const db = flashcardsDB.loadDB();
  flashcardsDB.recordAttempt(db, "नमस्ते", "Hello (n.)", "hi-en", true);
  flashcardsDB.recordAttempt(db, "नमस्ते", "Hello (n.)", "hi-en", false);
  flashcardsDB.recordAttempt(db, "नमस्ते", "Hello (n.)", "en-hi", true);
  const rows = await flashcardsAPI.stats();
  assert.strictEqual(rows.length, 2);
  const total = rows.reduce((acc, r) => ({ correct: acc.correct + r.correct, total: acc.total + r.total }), { correct: 0, total: 0 });
  assert.deepStrictEqual(total, { correct: 2, total: 3 });
  console.log("All frontend core tests passed.");
})();
