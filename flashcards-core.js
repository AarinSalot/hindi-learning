(function (global) {
  function normalize(s) {
    return s.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, "").trim();
  }

  function variants(answer) {
    const set = new Set();
    const push = (s) => {
      const n = normalize(s);
      if (n) set.add(n);
    };
    const base = answer.split("(")[0].trim();
    push(base);
    answer.split("/").forEach((part) => {
      const clean = part.split("(")[0].trim();
      push(clean);
      if (clean.toLowerCase().startsWith("to ")) {
        push(clean.slice(3));
      }
    });
    return set;
  }

  function transliterateHindi(hindi) {
    const independentVowels = {
      अ: "a",
      आ: "aa",
      इ: "i",
      ई: "ee",
      उ: "u",
      ऊ: "oo",
      ए: "e",
      ऐ: "ai",
      ओ: "o",
      औ: "au",
    };
    const depVowels = {
      "ा": "aa",
      "ि": "i",
      "ी": "ee",
      "ु": "u",
      "ू": "oo",
      "े": "e",
      "ै": "ai",
      "ो": "o",
      "ौ": "au",
    };
    const consonants = {
      क: "k",
      ख: "kh",
      ग: "g",
      घ: "gh",
      ङ: "ng",
      च: "ch",
      छ: "chh",
      ज: "j",
      झ: "jh",
      ञ: "ny",
      ट: "t",
      ठ: "th",
      ड: "d",
      ढ: "dh",
      ण: "n",
      त: "t",
      थ: "th",
      द: "d",
      ध: "dh",
      न: "n",
      प: "p",
      फ: "ph",
      ब: "b",
      भ: "bh",
      म: "m",
      य: "y",
      र: "r",
      ल: "l",
      व: "v",
      श: "sh",
      ष: "sh",
      स: "s",
      ह: "h",
      क्ष: "ksh",
      त्र: "tr",
      ज्ञ: "gya",
      "ड़": "d",
      "ढ़": "dh",
      "फ़": "f",
      "ज़": "z",
    };
    const modifiers = { "ं": "n", "ः": "h", "ँ": "n" };
    const virama = "्";

    let out = "";
    let i = 0;
    const n = hindi.length;

    while (i < n) {
      const ch = hindi[i];
      const two = hindi.slice(i, i + 2);

      if (two in consonants) {
        out += processConsonant(two);
        i += 2;
        continue;
      }

      if (ch in consonants) {
        out += processConsonant(ch);
        i += 1;
        continue;
      }

      if (ch in independentVowels) {
        out += independentVowels[ch];
      } else if (ch in modifiers && out) {
        out += modifiers[ch];
      } else if (/\s/.test(ch)) {
        out += " ";
      }
      i++;
    }

    return out.trim();

    function processConsonant(c) {
      const s = consonants[c];
      const next = hindi[i + c.length] || "";

      if (next === virama) {
        i += 1; // consume virama
        return s;
      }

      if (next in depVowels) {
        i += 1; // consume dependent vowel
        return s + depVowels[next];
      }

      // If a consonant or modifier follows, this syllable uses inherent 'a'.
      // Otherwise it's final/space/punctuation; drop the final 'a' because
      // that's how people type Hinglish (variants add it back).
      if (next && ((next in consonants) || (next in modifiers))) {
        return s + "a";
      }
      return s;
    }
  }

  function hinglishVariants(hindi) {
    const set = new Set();
    const push = (s) => {
      const n = normalize(s);
      if (n) set.add(n);
    };

    const rules = [
      (s) => s.replace(/aa/g, "a"),
      // shorten aa only before a consonant cluster (shaastr -> shastr, but keep raaj)
      (s) => s.replace(/aa(?=[^aeiou\s]{2})/g, "a"),
      // nasalized final -aan is often typed -oon/-on (kahaan -> kahoon/kahon)
      (s) => s.replace(/aan(?=\s|$)/g, "oon"),
      (s) => s.replace(/aan(?=\s|$)/g, "on"),
      (s) => s.replace(/ee/g, "i"),
      (s) => s.replace(/ee/g, "ii"),
      (s) => s.replace(/oo/g, "u"),
      (s) => s.replace(/oo/g, "o"),
      (s) => s.replace(/oo/g, "uu"),
      (s) => s.replace(/aa([ \-][^aeiou])/g, "a$1"),
      (s) => s.replace(/([^aeiou])anaa?$/i, "$1na"),
      (s) => s.replace(/([^aeiou])anaa?$/i, "$1n"),
      // Hinglish often drops the inherent 'a' between consonants:
      // ladakaa -> ladkaa, kamaraa -> kamraa, raajaneeti -> raajneeti
      (s) => s.replace(/([aeiou][^aeiou\s])a(?=[^aeiou\s])/g, "$1"),
    ];

    // Apply each rule repeatedly so combinations work
    // (e.g. schwa drop + ee -> ii + aa -> a).
    // Let each occurrence of "aa" shorten independently
    // (darwaazaa -> darwaaza / darwazaa / darwaza).
    const partialAa = (s) => {
      const parts = s.split("aa");
      const k = parts.length - 1;
      if (k < 1 || k > 5) return [s];
      const out = [];
      for (let mask = 0; mask < 1 << k; mask++) {
        let res = parts[0];
        for (let i = 0; i < k; i++) {
          res += (mask & (1 << i)) ? "a" : "aa";
          res += parts[i + 1];
        }
        out.push(res);
      }
      return out;
    };

    const expand = (start, depth = 3) => {
      const forms = new Set([start]);
      for (let d = 0; d < depth; d++) {
        for (const form of [...forms]) {
          for (const rule of rules) {
            const next = rule(form);
            if (next && next !== form) forms.add(next);
          }
          if (!/[aeiou]$/.test(form)) forms.add(form + "a");
        }
      }
      for (const form of [...forms]) {
        for (const p of partialAa(form)) forms.add(p);
      }
      return [...forms];
    };

    const consonantRules = [
      [/chh/g, "ch"],
      [/kh/g, "k"],
      [/gh/g, "g"],
      [/th/g, "t"],
      [/dh/g, "d"],
      [/ph/g, "p"],
      [/bh/g, "b"],
      [/v/g, "w"],
      [/z/g, "j"],
    ];

    const expandConsonants = (start, depth = 3) => {
      const forms = new Set([start]);
      for (let d = 0; d < depth; d++) {
        for (const form of [...forms]) {
          for (const [re, rep] of consonantRules) {
            const next = form.replace(re, rep);
            if (next !== form) forms.add(next);
          }
        }
      }
      return [...forms];
    };

    // New mapping (ड़ -> d) and older mapping (ड़ -> r, e.g. larakaa).
    const bases = [
      transliterateHindi(hindi),
      transliterateHindi(hindi.replace(/ड़/g, "र")),
    ];

    for (const base of bases) {
      for (const form of expand(base)) {
        push(form);
        for (const consonantForm of expandConsonants(form)) {
          for (const relaxedForm of expand(consonantForm)) {
            push(relaxedForm);
          }
        }
      }
    }

    return set;
  }

  function allAcceptedAnswers(card, direction, overrides) {
    const [hindi, english] = card;
    const set = new Set();
    if (direction === "en-hi") {
      // English -> Hindi: accept real Hindi and Hinglish romanization.
      hinglishVariants(hindi).forEach((v) => {
        if (v) set.add(v);
      });
      const dev = normalize(hindi);
      if (dev) set.add(dev);
    } else {
      // Hindi -> English: accept only English meanings.
      variants(english).forEach((v) => {
        if (v) set.add(v);
      });
    }
    if (overrides) {
      overrides.forEach((o) => {
        const n = normalize(o);
        if (n) set.add(n);
      });
    }
    return set;
  }

  function shuffle(arr) {
    const a = [...arr];
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }

  function shuffleNoRepeat(items) {
    const cards = [...items];
    if (cards.length < 3) return shuffle(cards);

    function same(a, b) {
      return a[0] === b[0] && a[1] === b[1];
    }

    while (true) {
      const attempt = shuffle(cards);
      let ok = true;
      for (let i = 0; i < attempt.length - 1; i++) {
        if (same(attempt[i], attempt[i + 1])) {
          ok = false;
          break;
        }
      }
      if (ok) return attempt;
    }
  }

  global.normalize = normalize;
  global.variants = variants;
  global.transliterateHindi = transliterateHindi;
  global.hinglishVariants = hinglishVariants;
  global.allAcceptedAnswers = allAcceptedAnswers;
  global.shuffle = shuffle;
  global.shuffleNoRepeat = shuffleNoRepeat;

  if (typeof module !== "undefined" && module.exports) {
    module.exports = {
      normalize,
      variants,
      transliterateHindi,
      hinglishVariants,
      allAcceptedAnswers,
      shuffle,
      shuffleNoRepeat,
    };
  }
})(typeof window !== "undefined" ? window : global);
