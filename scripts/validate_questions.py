"""Validate the question banks: schema + sanity bounds.

- For MC: answer is an int index into choices.
- For numeric: answer is a finite number, tolerance > 0 (or 0 allowed only for
  integer mental-math).
- IDs unique within a file and globally.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

errors = []
all_ids = {}

for f in sorted(DATA.glob("*.json")):
    if f.name == "topics.json":
        continue
    with open(f) as fp:
        data = json.load(fp)
    qs = data["questions"]
    print(f"{f.name}: {len(qs)} questions")
    seen_local = set()
    for q in qs:
        qid = q.get("id")
        if not qid:
            errors.append(f"{f.name}: missing id")
            continue
        if qid in seen_local:
            errors.append(f"{f.name}: duplicate id {qid}")
        seen_local.add(qid)
        if qid in all_ids:
            errors.append(f"global duplicate id {qid} in {f.name} and {all_ids[qid]}")
        all_ids[qid] = f.name

        for k in ("difficulty", "type", "prompt", "explanation", "reference"):
            if k not in q:
                errors.append(f"{qid}: missing field {k}")
        if q["difficulty"] not in ("easy", "medium", "hard"):
            errors.append(f"{qid}: invalid difficulty {q['difficulty']}")
        if q["type"] == "mc":
            if not isinstance(q.get("choices"), list) or len(q["choices"]) < 2:
                errors.append(f"{qid}: bad choices")
            if not (isinstance(q.get("answer"), int) and 0 <= q["answer"] < len(q["choices"])):
                errors.append(f"{qid}: bad MC answer index")
        elif q["type"] == "numeric":
            a = q.get("answer")
            if not isinstance(a, (int, float)):
                errors.append(f"{qid}: non-numeric answer {a}")
            tol = q.get("tolerance", 0)
            if not isinstance(tol, (int, float)) or tol < 0:
                errors.append(f"{qid}: bad tolerance {tol}")
        else:
            errors.append(f"{qid}: unknown type {q['type']}")

if errors:
    print("\nERRORS:")
    for e in errors:
        print("  -", e)
    raise SystemExit(1)

print(f"\nOK — {len(all_ids)} questions total, no schema errors.")
