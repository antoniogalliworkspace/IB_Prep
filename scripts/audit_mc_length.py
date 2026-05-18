"""Audit MC questions for length bias.

Flags questions where the correct answer is materially longer than the
average of the distractors. Outputs a CSV-style summary and the worst N
offenders so they can be rebalanced.
"""
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

rows = []  # (skew_ratio, file, id, correct_len, distractor_avg, correct_text)

for f in sorted(DATA.glob("*.json")):
    if f.name == "topics.json":
        continue
    qs = json.load(open(f))["questions"]
    for q in qs:
        if q["type"] != "mc":
            continue
        lens = [len(c) for c in q["choices"]]
        a = q["answer"]
        correct_len = lens[a]
        other = [lens[i] for i in range(len(lens)) if i != a]
        avg_other = mean(other) if other else 0
        skew = correct_len / max(1, avg_other)
        rows.append((skew, f.name, q["id"], correct_len, avg_other, q["choices"][a]))

# Summary
total_mc = len(rows)
biased_30 = sum(1 for r in rows if r[0] >= 1.30)
biased_50 = sum(1 for r in rows if r[0] >= 1.50)
correct_is_longest = 0
for f in sorted(DATA.glob("*.json")):
    if f.name == "topics.json":
        continue
    for q in json.load(open(f))["questions"]:
        if q["type"] != "mc":
            continue
        lens = [len(c) for c in q["choices"]]
        if lens.index(max(lens)) == q["answer"]:
            correct_is_longest += 1

print(f"Total MC questions: {total_mc}")
print(f"  Correct answer is the LONGEST choice: {correct_is_longest} ({100*correct_is_longest/total_mc:.0f}%)")
print(f"  Correct ≥ 1.3× distractor avg: {biased_30} ({100*biased_30/total_mc:.0f}%)")
print(f"  Correct ≥ 1.5× distractor avg: {biased_50} ({100*biased_50/total_mc:.0f}%)")

print("\nTop 40 most biased (correct vs distractor-avg ratio):")
rows.sort(reverse=True)
for skew, fname, qid, cl, da, txt in rows[:40]:
    print(f"  {skew:4.2f}× | {fname[:6]:6s} | {qid:14s} | correct={cl:3d} avg-distractor={da:5.1f} | {txt[:80]}")
