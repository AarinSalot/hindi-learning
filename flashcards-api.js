(function (global) {
  const VOCAB_DIR = "vocab/";

  // Offline queue: actions saved when server is unreachable.
  const QUEUE_KEY = "hindi-flashcards-queue";

  const api = {
    server: false,
    online: true,
  };

  async function init() {
    try {
      const res = await fetch("/api/health", { cache: "no-store" });
      if (res.ok) {
        let data = {};
        try {
          data = await res.json();
        } catch {}
        api.server = data && data.ok !== false;
      } else {
        api.server = false;
      }
    } catch {
      api.server = false;
    }
    api.online = navigator.onLine !== false;
    window.addEventListener("online", () => {
      api.online = true;
      flushQueue();
    });
    window.addEventListener("offline", () => (api.online = false));
    flushQueue();
  }

  function loadQueue() {
    try {
      return JSON.parse(localStorage.getItem(QUEUE_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveQueue(queue) {
    try {
      localStorage.setItem(QUEUE_KEY, JSON.stringify(queue));
    } catch {}
  }

  async function postJson(url, body) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error("server error " + res.status);
    return res.json();
  }

  async function getJson(url) {
    const res = await fetch(url, { cache: "no-store" });
    if (!res.ok) throw new Error("server error " + res.status);
    return res.json();
  }

  async function flushQueue() {
    if (!api.server || !api.online) return;
    const queue = loadQueue();
    if (!queue.length) return;
    const remaining = [];
    for (const action of queue) {
      try {
        if (action.type === "attempt") {
          await postJson("/api/attempt", action.payload);
        } else if (action.type === "override") {
          await postJson("/api/override", action.payload);
        }
      } catch {
        remaining.push(action);
      }
    }
    saveQueue(remaining);
  }

  function queueAction(type, payload) {
    const queue = loadQueue();
    queue.push({ type, payload, ts: Date.now() });
    saveQueue(queue);
  }

  async function loadLists() {
    if (api.server && api.online) {
      try {
        return await getJson("/api/lists");
      } catch {}
    }
    try {
      const res = await fetch(VOCAB_DIR + "lists.txt");
      if (!res.ok) return [];
      const text = await res.text();
      return text
        .split("\n")
        .map((l) => l.trim())
        .filter((l) => l && !l.startsWith("#"));
    } catch {
      return [];
    }
  }

  async function loadCards(listName) {
    if (api.server && api.online) {
      try {
        const url = listName ? `/api/cards?list=${encodeURIComponent(listName)}` : "/api/cards";
        return await getJson(url);
      } catch {}
    }
    // Fallback: load from static files
    function toFile(name) {
      return name.endsWith(".txt") ? name : name + ".txt";
    }
    const files = listName
      ? [VOCAB_DIR + toFile(listName)]
      : (await loadLists())
          .filter((f) => f !== "all-words.txt")
          .map((f) => VOCAB_DIR + toFile(f));
    const results = await Promise.all(
      files.map(async (file) => {
        const cards = [];
        try {
          const res = await fetch(file);
          if (!res.ok) return cards;
          const text = await res.text();
          for (let line of text.split("\n")) {
            line = line.trim();
            if (!line || line.startsWith("#")) continue;
            const parts = line.split("|");
            if (parts.length < 2) continue;
            cards.push([parts[0].trim(), parts.slice(1).join("|").trim()]);
          }
        } catch {}
        return cards;
      })
    );
    return results.flat();
  }

  async function recordAttempt(card, direction, correct, override) {
    const [hindi, english] = card;
    const payload = { hindi, english, direction, correct, override: override || "" };
    if (api.server && api.online) {
      try {
        await postJson("/api/attempt", payload);
        return;
      } catch {
        // fall through to local fallback + queue
      }
    }
    flashcardsDB.recordAttempt(flashcardsDB.loadDB(), hindi, english, direction, correct, override);
    if (api.server) queueAction("attempt", payload);
  }

  async function addOverride(card, direction, answer) {
    const [hindi, english] = card;
    const payload = { hindi, english, direction, answer };
    if (api.server && api.online) {
      try {
        await postJson("/api/override", payload);
        return;
      } catch {}
    }
    // Always persist locally too
    flashcardsDB.recordAttempt(flashcardsDB.loadDB(), hindi, english, direction, true, answer);
    if (api.server) queueAction("override", payload);
  }

  async function overridesFor(card, direction) {
    const [hindi, english] = card;
    if (api.server && api.online) {
      try {
        const url = `/api/overrides?${new URLSearchParams({ hindi, english, direction })}`;
        return await getJson(url);
      } catch {}
    }
    return flashcardsDB.overridesFor(flashcardsDB.loadDB(), hindi, english, direction);
  }

  async function stats() {
    if (api.server && api.online) {
      try {
        return await getJson("/api/stats");
      } catch {}
    }
    const db = flashcardsDB.loadDB();
    const rows = [];
    for (const [key, card] of Object.entries(db.cards || {})) {
      const parts = key.split(" | ");
      if (parts.length < 2) continue;
      const hindi = parts[0];
      const english = parts.slice(1).join(" | ");
      for (const direction of ["hi-en", "en-hi"]) {
        const rec = card[direction];
        if (!rec || !rec.attempts) continue;
        rows.push({
          hindi,
          english,
          dir: direction,
          correct: rec.correct || 0,
          total: rec.attempts || 0,
        });
      }
    }
    return rows;
  }

  global.flashcardsAPI = {
    init,
    loadLists,
    loadCards,
    recordAttempt,
    addOverride,
    overridesFor,
    stats,
    flushQueue,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = global.flashcardsAPI;
  }
})(typeof window !== "undefined" ? window : global);
