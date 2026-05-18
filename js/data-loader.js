/* Loads topics + per-topic question banks. */
window.IBData = (function () {
  const TOPIC_FILES = {
    "corporate-finance": "data/corporate-finance.json",
    "valuation":         "data/valuation.json",
    "ma":                "data/ma.json",
    "dcf":               "data/dcf.json",
    "comps":             "data/comps.json",
    "macro":             "data/macro.json",
    "math":              "data/math.json"
  };

  let topics = null;
  const banks = {};

  async function loadTopics() {
    if (topics) return topics;
    const res = await fetch("data/topics.json");
    const json = await res.json();
    topics = json.topics;
    return topics;
  }

  async function loadBank(topicId) {
    if (banks[topicId]) return banks[topicId];
    const file = TOPIC_FILES[topicId];
    if (!file) throw new Error("Unknown topic: " + topicId);
    const res = await fetch(file);
    const json = await res.json();
    banks[topicId] = json.questions || [];
    return banks[topicId];
  }

  async function loadAllBanks() {
    const t = await loadTopics();
    await Promise.all(t.map((x) => loadBank(x.id)));
    return banks;
  }

  function getBank(topicId) { return banks[topicId] || []; }

  function getAllQuestions() {
    const out = [];
    for (const id in banks) {
      banks[id].forEach((q) => out.push({ ...q, topicId: id }));
    }
    return out;
  }

  return { loadTopics, loadBank, loadAllBanks, getBank, getAllQuestions };
})();
