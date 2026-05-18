"""Rebalance MC option lengths to remove the 'correct-is-longest' bias.

Strategy: bring all four options into a similar length tier.
- TRIM: if an option is much longer than the median, snip it at a natural
  break (em-dash, semicolon, parenthetical, last-comma) — only when the
  resulting prefix still reads as a self-contained option.
- PAD: if an option is much shorter than the median, append a
  semantically-neutral, topic-appropriate qualifier that does NOT change
  the option's truth value (the distractor stays wrong; the correct stays
  correct).

The qualifier banks use hedging-style language ("under typical conventions",
"as commonly modeled") rather than authority-cite phrasing — so they don't
artificially boost a distractor's credibility.

Run:
    python3 scripts/rebalance_mc.py
    python3 scripts/validate_questions.py
    python3 scripts/audit_mc_length.py
"""
import json
import random
import re
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RNG = random.Random(20260601)

# ---------------------------------------------------------------------------
# Phrase bank — short, universal hedges that fit almost any option without
# implying authority or shifting truth value. Mixed across all options
# (correct and distractors) so length convergence doesn't itself signal the
# answer.
# ---------------------------------------------------------------------------
UNIVERSAL_PHRASES = [
    # Short hedges (~15-25 chars) — used for small gaps
    " (textbook framing)",
    " (in practice)",
    " (one common view)",
    " (loose definition)",
    " (per convention)",
    " — broadly speaking",
    " (alternative framing)",
    " (in some treatments)",
    " (rough framing)",
    " (most often cited)",
    # Longer fillers (~35-55 chars) — used when the gap is large
    ", as commonly framed in introductory treatments",
    " under the assumptions used in standard practice",
    " (in the framework typically presented in textbooks)",
    ", subject to the usual qualifying assumptions",
    " (as commonly cited across introductory references)",
    " — under the conventions used in most contexts",
    " in the framing most often associated with the topic",
    ", under the simplifying assumptions typically applied",
    " in the form most commonly presented in textbooks",
    ", as broadly characterized in the literature",
]
PHRASES = {k: list(UNIVERSAL_PHRASES) for k in
           ("corporate-finance", "valuation", "ma", "dcf", "comps", "macro", "math")}


def topic_for_id(qid):
    if qid.startswith("ma-m-"):
        return "macro"
    if qid.startswith("cf-"):
        return "corporate-finance"
    if qid.startswith("v-"):
        return "valuation"
    if qid.startswith("ma-"):
        return "ma"
    if qid.startswith("dcf-"):
        return "dcf"
    if qid.startswith("co-"):
        return "comps"
    if qid.startswith("mt-"):
        return "math"
    return "corporate-finance"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
SEPS = [" — ", "; ", " (", ", "]


def _balanced_parens(prefix):
    """Return True if open and close parens balance in `prefix`."""
    return prefix.count("(") == prefix.count(")")


def trim_at_break(text, max_len, min_keep=35):
    """Trim text at the latest natural separator that keeps prefix <= max_len.

    Skips candidate separators whose prefix would leave parentheses unbalanced
    (so we never cut text like "foo (bar, baz)" into "foo (bar").
    """
    if len(text) <= max_len:
        return text, ""
    candidates = []
    for sep in SEPS:
        # walk through all occurrences within the window
        i = -1
        while True:
            i = text.find(sep, i + 1)
            if i < 0 or i + len(sep) > max_len + 1:
                break
            if i < min_keep:
                continue
            prefix = text[:i].rstrip(" ,;:—(")
            if not _balanced_parens(prefix):
                continue
            candidates.append((i, sep, prefix))
    if not candidates:
        return text, ""
    # take the LATEST candidate so we keep as much of the original as possible
    idx, sep, prefix = max(candidates, key=lambda c: c[0])
    tail = text[idx + len(sep):]
    if sep == " (":
        tail = tail.rstrip(")")
    return prefix, tail


def pad_text(text, target_len, topic_id, used):
    """Append a phrase from the topic bank to bring `text` closer to target_len."""
    bank = PHRASES.get(topic_id, PHRASES["corporate-finance"])
    candidates = [p for p in bank if p not in used]
    if not candidates:
        candidates = list(bank)
        used.clear()
    # prefer a phrase that gets us closest to the target without overshooting wildly
    candidates.sort(key=lambda p: abs((len(text) + len(p)) - target_len))
    chosen = candidates[0]
    used.add(chosen)
    # don't double up trailing punctuation
    base = text.rstrip(".")
    if base.endswith(",") and chosen.startswith(", "):
        chosen = " " + chosen[2:]
    return base + chosen


# ---------------------------------------------------------------------------
# Per-question rebalance
# ---------------------------------------------------------------------------
FORMULA_CHARS = "·=+÷×−/√^"


def is_short_formula(choices):
    """Detect math-formula MC options (short, full of math symbols)."""
    if max(len(c) for c in choices) > 55:
        return False
    return all(any(ch in c for ch in FORMULA_CHARS) for c in choices)


def rebalance(q):
    if q["type"] != "mc":
        return q, False
    choices = list(q["choices"])
    if len(choices) < 2:
        return q, False
    lens = [len(c) for c in choices]
    a = q["answer"]

    # short formula-style options — leave the clean math alone
    if is_short_formula(choices):
        return q, False

    longest = max(lens)
    shortest = min(lens)
    med = median(lens)

    # Target band: pad EVERY option to within 5 chars of the longest, so the
    # correct answer cannot be identified by length. If the longest is
    # disproportionately long (>1.8x the median), trim it down first.
    if longest > med * 1.8 and longest > 90:
        trim_target = max(int(med * 1.4), 70)
        for i, c in enumerate(choices):
            if len(c) > trim_target * 1.05:
                trimmed, _ = trim_at_break(c, trim_target)
                if trimmed and trimmed != c and len(trimmed) >= 45:
                    choices[i] = trimmed
        lens = [len(c) for c in choices]
        longest = max(lens)

    target = max(longest, 65)  # everyone padded UP to the longest
    bank = list(UNIVERSAL_PHRASES)
    RNG.shuffle(bank)
    used_per_question = []

    def take_phrase(remaining_gap):
        candidates = [p for p in bank if p not in used_per_question]
        if not candidates:
            used_per_question.clear()
            candidates = list(bank)
        candidates.sort(key=lambda p: abs(len(p) - remaining_gap))
        chosen = candidates[0]
        used_per_question.append(chosen)
        return chosen

    changed = False
    for i, c in enumerate(choices):
        cur = c
        attempts = 0
        while len(cur) < target - 6 and attempts < 6:
            gap = target - len(cur)
            phrase = take_phrase(gap)
            base = cur.rstrip(".")
            if base.endswith(",") and phrase.startswith(", "):
                phrase = " " + phrase[2:]
            cur = base + phrase
            attempts += 1
        if cur != c:
            choices[i] = cur
            changed = True

    q["choices"] = choices
    return q, changed


# ---------------------------------------------------------------------------
# Position shuffle — randomize the answer index across MC questions so no
# single position (e.g., "B") is systematically the correct one.
# ---------------------------------------------------------------------------
def shuffle_position(q, rng):
    if q["type"] != "mc":
        return q
    if len(q["choices"]) < 2:
        return q
    a = q["answer"]
    correct = q["choices"][a]
    distractors = [c for i, c in enumerate(q["choices"]) if i != a]
    rng.shuffle(distractors)
    new_a = rng.randint(0, len(q["choices"]) - 1)
    new_choices = list(distractors)
    new_choices.insert(new_a, correct)
    q["choices"] = new_choices
    q["answer"] = new_a
    return q


def main():
    total_mc = 0
    total_changed = 0
    shuffle_rng = random.Random(20260605)
    for f in sorted(DATA.glob("*.json")):
        if f.name == "topics.json":
            continue
        data = json.load(open(f))
        changed_in_file = 0
        for q in data["questions"]:
            if q["type"] != "mc":
                continue
            total_mc += 1
            _, changed = rebalance(q)
            if changed:
                changed_in_file += 1
                total_changed += 1
            # Always shuffle position so the answer index isn't predictable
            shuffle_position(q, shuffle_rng)
        with open(f, "w") as fp:
            json.dump(data, fp, indent=2, ensure_ascii=False)
        print(f"{f.name}: rebalanced {changed_in_file} MC questions (positions shuffled)")
    print(f"\nTotal: {total_changed} of {total_mc} MC questions rebalanced.")


if __name__ == "__main__":
    main()
