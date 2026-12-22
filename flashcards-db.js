(function (global) {
  const DB_KEY = "hindi-flashcards-db";

  function loadDB() {
    try {
      const raw = localStorage.getItem(DB_KEY);
      if (raw) {
        const db = JSON.parse(raw);
        if (!db.cards) db.cards = {};
        return db;
      }
    } catch (e) {
      // ignore corrupt localStorage
    }
    return { version: 1, cards: {} };
  }

  function saveDB(db) {
    try {
      localStorage.setItem(DB_KEY, JSON.stringify(db));
    } catch (e) {
      // storage may be full or disabled
    }
  }

  function cardKey(hindi, english) {
    return `${hindi.trim()} | ${english.trim()}`;
  }

  function normalize(s) {
    return s
      .toString()
      .toLowerCase()
      .replace(/[^\p{L}\p{N}\s]/gu, "")
      .trim();
  }

  function ensureDirRec(card, direction) {
    if (!card[direction]) {
      card[direction] = { attempts: 0, correct: 0, wrong: 0, overrides: [] };
    }
    return card[direction];
  }

  function recordAttempt(db, hindi, english, direction, correct, override) {
    const key = cardKey(hindi, english);
    const card = db.cards[key] || (db.cards[key] = {});
    const rec = ensureDirRec(card, direction);
    rec.attempts += 1;
    if (correct || override) {
      rec.correct += 1;
    } else {
      rec.wrong += 1;
    }
    if (override && !rec.overrides.includes(override)) {
      rec.overrides.push(override);
    }
    saveDB(db);
  }

  function overridesFor(db, hindi, english, direction) {
    const key = cardKey(hindi, english);
    const card = db.cards[key] || {};
    const rec = card[direction] || {};
    return (rec.overrides || [])
      .map((o) => normalize(o))
      .filter((o) => o);
  }

  function statSummary(db) {
    const lines = [];
    for (const [key, card] of Object.entries(db.cards)) {
      for (const direction of ["hi-en", "en-hi"]) {
        const rec = card[direction];
        if (!rec || !rec.attempts) continue;
        const c = rec.correct || 0;
        const w = rec.wrong || 0;
        const total = rec.attempts;
        const pct = total ? Math.round((100 * c) / total) : 0;
        const label = direction === "hi-en" ? "Hindi→Eng" : "Eng→Hindi";
        lines.push(`${label} ${c}/${total} (${pct}%) — ${key}`);
      }
    }
    return lines.join("\n");
  }

  global.flashcardsDB = {
    loadDB,
    saveDB,
    recordAttempt,
    overridesFor,
    statSummary,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = global.flashcardsDB;
  }
})(typeof window !== "undefined" ? window : global);
