/* ============================================================
   IB Prep — main app
   ============================================================ */
(() => {
  const STORAGE_KEY = "ibprep.state.v1";

  // ---------- State ----------
  const state = {
    topics: [],
    currentTopic: null,
    currentMode: "practice", // practice | timed | exam
    currentDiff: "all",      // all | easy | medium | hard
    session: null,           // { questions, idx, answers, startedAt, mode, topicId }
    timer: null,
    stats: loadStats()
  };

  // ---------- Persistence ----------
  function loadStats() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return { answered: 0, correct: 0, perTopic: {} };
      return JSON.parse(raw);
    } catch { return { answered: 0, correct: 0, perTopic: {} }; }
  }
  function saveStats() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state.stats)); } catch {}
  }
  function recordAnswer(topicId, correct) {
    state.stats.answered++;
    if (correct) state.stats.correct++;
    const t = state.stats.perTopic[topicId] = state.stats.perTopic[topicId] || { answered: 0, correct: 0 };
    t.answered++;
    if (correct) t.correct++;
    saveStats();
  }

  // ---------- Navigation ----------
  function showView(id) {
    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    document.getElementById(id).classList.add("active");
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  // ---------- Home: render topics ----------
  function renderTopics() {
    const grid = document.getElementById("topic-grid");
    grid.innerHTML = "";
    state.topics.forEach((t) => {
      const bank = IBData.getBank(t.id);
      const card = document.createElement("button");
      card.className = "topic-card";
      card.style.setProperty("--card-gradient", t.gradient);
      card.innerHTML = `
        <div class="topic-icon">${t.icon}</div>
        <div class="topic-name">${t.name}</div>
        <div class="topic-count">${bank.length} questions</div>
      `;
      card.addEventListener("click", () => openTopic(t.id));
      grid.appendChild(card);
    });
  }

  function renderStats() {
    const total = IBData.getAllQuestions().length;
    document.getElementById("stat-total").textContent = total;
    document.getElementById("stat-answered").textContent = state.stats.answered;
    const acc = state.stats.answered ? Math.round((state.stats.correct / state.stats.answered) * 100) + "%" : "—";
    document.getElementById("stat-accuracy").textContent = acc;
  }

  // ---------- Topic view ----------
  function openTopic(topicId) {
    state.currentTopic = topicId;
    state.currentMode = "practice";
    state.currentDiff = "all";
    const t = state.topics.find((x) => x.id === topicId);
    document.getElementById("topic-title").textContent = t.name;
    document.getElementById("topic-description").textContent = t.description;
    document.querySelectorAll(".diff-chip").forEach((c) => c.classList.toggle("active", c.dataset.diff === "all"));
    showView("view-topic");
  }

  // ---------- Session ----------
  function pickQuestions(topicId, mode, diff) {
    let pool = topicId === "__mixed__"
      ? IBData.getAllQuestions()
      : IBData.getBank(topicId).map((q) => ({ ...q, topicId }));

    if (diff && diff !== "all") pool = pool.filter((q) => q.difficulty === diff);
    pool = shuffle(pool);
    const limit = mode === "exam" ? 10 : (mode === "timed" ? 10 : pool.length);
    return pool.slice(0, Math.min(limit, pool.length));
  }

  function startSession(topicId, mode, diff) {
    const qs = pickQuestions(topicId, mode, diff);
    if (qs.length === 0) {
      alert("No questions match this filter yet.");
      return;
    }
    state.session = {
      questions: qs,
      idx: 0,
      answers: [],
      startedAt: Date.now(),
      mode,
      topicId
    };
    showView("view-question");
    renderQuestion();
  }

  function renderQuestion() {
    const s = state.session;
    if (!s) return;
    const q = s.questions[s.idx];

    document.getElementById("q-counter").textContent = `${s.idx + 1} / ${s.questions.length}`;
    document.getElementById("q-bar-fill").style.width = `${((s.idx) / s.questions.length) * 100}%`;

    const topic = state.topics.find((t) => t.id === (q.topicId || s.topicId));
    document.getElementById("q-topic").textContent = topic ? topic.name : "—";
    const diffEl = document.getElementById("q-difficulty");
    diffEl.textContent = q.difficulty;
    diffEl.className = "q-chip " + q.difficulty;

    document.getElementById("q-prompt").textContent = q.prompt;

    const opts = document.getElementById("q-options");
    const inputWrap = document.getElementById("q-input-wrap");
    const input = document.getElementById("q-input");

    opts.innerHTML = "";
    if (q.type === "mc") {
      inputWrap.style.display = "none";
      q.choices.forEach((choice, i) => {
        const b = document.createElement("button");
        b.className = "q-option";
        b.textContent = `${String.fromCharCode(65 + i)}. ${choice}`;
        b.dataset.index = i;
        b.addEventListener("click", () => {
          document.querySelectorAll(".q-option").forEach((o) => o.classList.remove("selected"));
          b.classList.add("selected");
        });
        opts.appendChild(b);
      });
    } else {
      inputWrap.style.display = "";
      input.value = "";
      input.focus();
    }

    document.getElementById("q-feedback").hidden = true;
    document.getElementById("btn-submit").hidden = false;
    document.getElementById("btn-next").hidden = true;

    setupTimer(q);
  }

  function setupTimer(q) {
    const el = document.getElementById("q-timer");
    if (state.timer) { clearInterval(state.timer); state.timer = null; }
    if (state.session.mode === "timed" || state.session.mode === "exam") {
      let remaining = 90;
      el.textContent = remaining + "s";
      el.classList.remove("warn", "danger");
      state.timer = setInterval(() => {
        remaining--;
        el.textContent = remaining + "s";
        el.classList.toggle("warn", remaining <= 30);
        el.classList.toggle("danger", remaining <= 10);
        if (remaining <= 0) {
          clearInterval(state.timer); state.timer = null;
          submitAnswer(true);
        }
      }, 1000);
    } else {
      el.textContent = "∞";
    }
  }

  function submitAnswer(timedOut) {
    const s = state.session;
    if (!s) return;
    const q = s.questions[s.idx];

    let userAnswer = null;
    let correct = false;

    if (q.type === "mc") {
      const picked = document.querySelector(".q-option.selected");
      if (!picked && !timedOut) return; // nothing selected
      userAnswer = picked ? parseInt(picked.dataset.index, 10) : null;
      correct = userAnswer === q.answer;
    } else {
      const val = parseUserNumber(document.getElementById("q-input").value);
      if (Number.isNaN(val) && !timedOut) return;
      userAnswer = val;
      const tol = q.tolerance ?? 0.01;
      correct = !Number.isNaN(val) && Math.abs(val - q.answer) <= tol;
    }

    s.answers.push({ qid: q.id, userAnswer, correct, timedOut: !!timedOut });
    recordAnswer(q.topicId || s.topicId, correct);

    revealFeedback(q, userAnswer, correct, timedOut);
  }

  function revealFeedback(q, userAnswer, correct, timedOut) {
    if (state.timer) { clearInterval(state.timer); state.timer = null; }
    document.querySelectorAll(".q-option").forEach((o) => {
      o.classList.add("disabled");
      const i = parseInt(o.dataset.index, 10);
      if (q.type === "mc") {
        if (i === q.answer) o.classList.add("correct");
        if (i === userAnswer && i !== q.answer) o.classList.add("wrong");
      }
    });

    const fb = document.getElementById("q-feedback");
    fb.hidden = false;
    const verdict = document.getElementById("q-verdict");
    verdict.className = "q-verdict " + (correct ? "good" : "bad");
    let correctText;
    if (q.type === "mc") {
      correctText = `Correct: ${String.fromCharCode(65 + q.answer)}. ${q.choices[q.answer]}`;
    } else {
      correctText = `Correct: ${q.answer}${q.unit ? " " + q.unit : ""}${q.tolerance ? " (± " + q.tolerance + ")" : ""}`;
    }
    verdict.textContent = timedOut
      ? "Time's up. " + correctText
      : (correct ? "Correct. " : "Incorrect. ") + correctText;

    document.getElementById("q-explanation").innerHTML = q.explanation || "";
    document.getElementById("q-reference").textContent = q.reference ? "Reference: " + q.reference : "";

    document.getElementById("btn-submit").hidden = true;
    document.getElementById("btn-next").hidden = false;
    renderStats();
  }

  function nextQuestion() {
    const s = state.session;
    if (!s) return;
    if (s.idx + 1 >= s.questions.length) {
      finishSession();
      return;
    }
    s.idx++;
    renderQuestion();
  }

  function finishSession() {
    const s = state.session;
    if (!s) return;
    if (state.timer) { clearInterval(state.timer); state.timer = null; }

    const total = s.questions.length;
    const right = s.answers.filter((a) => a.correct).length;
    const acc = total ? Math.round((right / total) * 100) : 0;
    const seconds = Math.round((Date.now() - s.startedAt) / 1000);

    document.getElementById("res-score").textContent = `${right} / ${total}`;
    document.getElementById("res-acc").textContent = acc + "%";
    document.getElementById("res-time").textContent = formatDuration(seconds);
    document.getElementById("results-sub").textContent = s.mode === "exam"
      ? "Exam mode — review each item below."
      : "Nice work. Review the explanations to lock it in.";

    const br = document.getElementById("res-breakdown");
    br.innerHTML = "";
    s.questions.forEach((q, i) => {
      const ans = s.answers[i];
      const row = document.createElement("div");
      row.className = "res-row " + (ans && ans.correct ? "good" : "bad");
      row.innerHTML = `
        <div class="res-mark">${ans && ans.correct ? "✓" : "✕"}</div>
        <div class="res-q">${escapeHtml(q.prompt)}</div>
      `;
      br.appendChild(row);
    });

    state.session = null;
    showView("view-results");
    renderStats();
  }

  // ---------- Number parsing ----------
  // iOS shows "," as the decimal separator in some locales (Italian, German,
  // French, etc.). Accept both "," and "." and reasonable thousands
  // separators so the user's locale never penalizes them.
  function parseUserNumber(raw) {
    if (raw == null) return NaN;
    let s = String(raw).trim();
    if (!s) return NaN;
    // strip whitespace, currency, percent, common units
    s = s.replace(/[\s$€£¥%]/g, "");
    // preserve a leading sign
    let sign = "";
    if (s.startsWith("-") || s.startsWith("+")) {
      sign = s[0] === "-" ? "-" : "";
      s = s.slice(1);
    }
    const lastDot = s.lastIndexOf(".");
    const lastComma = s.lastIndexOf(",");
    let normalized;
    if (lastDot >= 0 && lastComma >= 0) {
      // Both separators present — the rightmost one is the decimal
      if (lastComma > lastDot) {
        // European: "1.234,56" → 1234.56
        normalized = s.replace(/\./g, "").replace(",", ".");
      } else {
        // US: "1,234.56" → 1234.56
        normalized = s.replace(/,/g, "");
      }
    } else if (lastComma >= 0) {
      // Only commas. If a single comma followed by exactly 3 digits and the
      // input has no other separators ("1,000"), treat as thousands.
      // Otherwise treat the (last) comma as the decimal separator.
      const afterLast = s.length - lastComma - 1;
      const commaCount = (s.match(/,/g) || []).length;
      if (afterLast === 3 && commaCount === 1 && /^\d+,\d{3}$/.test(s)) {
        normalized = s.replace(/,/g, "");
      } else {
        normalized = s.slice(0, lastComma).replace(/,/g, "") + "." + s.slice(lastComma + 1);
      }
    } else {
      normalized = s;
    }
    // strip any residual non-numeric characters
    normalized = normalized.replace(/[^0-9.]/g, "");
    const out = parseFloat(sign + normalized);
    return out;
  }

  // ---------- Misc ----------
  function shuffle(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[c]));
  }
  function formatDuration(s) {
    if (s < 60) return s + "s";
    const m = Math.floor(s / 60), r = s % 60;
    return m + "m " + r + "s";
  }

  // ---------- Events ----------
  function wire() {
    // Back buttons
    document.querySelectorAll("[data-back]").forEach((b) =>
      b.addEventListener("click", () => {
        if (state.timer) { clearInterval(state.timer); state.timer = null; }
        state.session = null;
        showView("view-home");
        renderStats();
      })
    );

    // Mode cards
    document.querySelectorAll(".mode-card").forEach((c) =>
      c.addEventListener("click", () => {
        state.currentMode = c.dataset.mode;
        startSession(state.currentTopic, state.currentMode, state.currentDiff);
      })
    );

    // Difficulty chips
    document.querySelectorAll(".diff-chip").forEach((c) =>
      c.addEventListener("click", () => {
        document.querySelectorAll(".diff-chip").forEach((x) => x.classList.remove("active"));
        c.classList.add("active");
        state.currentDiff = c.dataset.diff;
      })
    );

    // Quick actions
    document.querySelectorAll(".action-btn").forEach((b) => {
      b.addEventListener("click", () => {
        const a = b.dataset.action;
        if (a === "mixed") startSession("__mixed__", "exam", "all");
        else if (a === "hard") startSession("__mixed__", "exam", "hard");
        else if (a === "reset") {
          if (confirm("Reset all progress?")) {
            state.stats = { answered: 0, correct: 0, perTopic: {} };
            saveStats();
            renderStats();
          }
        }
      });
    });

    // Submit / next
    document.getElementById("btn-submit").addEventListener("click", () => submitAnswer(false));
    document.getElementById("btn-next").addEventListener("click", () => nextQuestion());
    document.getElementById("q-input").addEventListener("keydown", (e) => {
      if (e.key === "Enter") submitAnswer(false);
    });

    // Results: retry
    document.querySelectorAll('[data-action="retry"]').forEach((b) =>
      b.addEventListener("click", () => {
        if (state.currentTopic) startSession(state.currentTopic, state.currentMode, state.currentDiff);
        else startSession("__mixed__", "exam", "all");
      })
    );
  }

  // ---------- Boot ----------
  async function init() {
    state.topics = await IBData.loadTopics();
    await IBData.loadAllBanks();
    renderTopics();
    renderStats();
    wire();
  }

  document.addEventListener("DOMContentLoaded", init);
})();
