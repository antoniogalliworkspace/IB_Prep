# CLAUDE.md — IB Prep

Guidance for future Claude sessions working on this repository.

## What this is

**IB Prep** is a Progressive Web App (PWA) that helps candidates prepare for
investment banking interviews. The curriculum is aligned with Rosenbaum &
Pearl's *Investment Banking: Valuation, LBOs, M&A, and IPOs* and covers seven
topics:

1. Corporate Finance
2. Valuation
3. M&A
4. DCF
5. Comparables Analysis
6. Macroeconomics
7. Math & Econometrics

The app is **vanilla HTML/CSS/JS** with no build step. It is installable on
iPhone via Safari → Share → **Add to Home Screen**, after which it launches
full-screen like a native app.

## Project layout

```
.
├── index.html                  # App shell — all four views (home, topic, question, results)
├── manifest.webmanifest        # PWA manifest (name, icons, theme)
├── service-worker.js           # Offline cache for assets + question banks
├── css/
│   └── styles.css              # Glassmorphism design system (iOS-inspired)
├── js/
│   ├── app.js                  # Main app logic, navigation, scoring, timer
│   └── data-loader.js          # Loads topics.json + per-topic banks
├── data/
│   ├── topics.json             # Topic catalog (name, icon, gradient, description)
│   ├── corporate-finance.json  # Question banks (one per topic)
│   ├── valuation.json
│   ├── ma.json
│   ├── dcf.json
│   ├── comps.json
│   ├── macro.json
│   └── math.json
├── icons/                      # PWA + Apple touch icons (180/192/512 + maskable)
├── scripts/
│   └── gen_icons.py            # PIL script that regenerates icons
└── CLAUDE.md                   # This file
```

## Running locally

No build step. Serve the folder over HTTP (a `file://` open will break the
service worker and `fetch()`):

```bash
python3 -m http.server 8765
# then open http://localhost:8765
```

For iPhone testing on the same Wi-Fi network, serve from your laptop and
visit `http://<laptop-ip>:8765` in Safari, then **Share → Add to Home Screen**.
Real PWA install on iOS requires HTTPS — for production, host on Vercel,
Netlify, GitHub Pages (custom domain w/ HTTPS), or any static host.

## Design system (glassmorphism)

The look is built from a few primitives in `css/styles.css`:

- **Background**: layered radial gradients + three blurred color "orbs"
  (`.bg-orb`) positioned around the viewport.
- **Glass cards**: the `.glass` class applies a translucent fill,
  semi-transparent 1px border, and `backdrop-filter: saturate(180%) blur(22px)`.
  Use it on any panel that should feel like iOS Control Center.
- **Accent palette**: `--accent` (blue), `--accent-2` (purple), `--accent-3`
  (teal). Buttons and gradients pull from these.
- **Type**: SF Pro stack with fallbacks; the hero uses a gradient text fill.
- **Safe areas**: padded with `env(safe-area-inset-*)` so the layout respects
  the iPhone notch / dynamic island and home indicator.

If you add a new visual surface, prefer the `.glass` class over rolling new
backgrounds — it keeps the design language coherent.

## Question schema

Every entry in a `data/<topic>.json` file is shaped like:

```jsonc
{
  "id": "cf-001",                       // unique string id
  "difficulty": "easy",                 // easy | medium | hard
  "type": "mc",                         // "mc" (multiple choice) or "numeric"
  "prompt": "Question text…",
  "choices": ["A", "B", "C", "D"],      // only for "mc"
  "answer": 1,                          // index for "mc", number for "numeric"
  "tolerance": 0.05,                    // only for "numeric" — accepted ± window
  "unit": "$",                          // optional display unit for "numeric"
  "explanation": "Why the answer is correct…",
  "reference": "Rosenbaum & Pearl, Ch. 3"
}
```

When adding numeric questions, **double-check the answer arithmetic** and pick
a tolerance that accommodates reasonable rounding paths. Example: for a WACC
answer of 6.7%, tolerance 0.1 is appropriate.

## Adding a new topic

1. Add an entry to `data/topics.json` (id, name, icon, description, gradient).
2. Create `data/<id>.json` with `{ "topic": "<id>", "questions": [...] }`.
3. Register the topic file in `js/data-loader.js` (`TOPIC_FILES`).
4. Add the file to the precache list in `service-worker.js`.
5. Bump the cache version in `service-worker.js` (e.g. `ibprep-v1` → `v2`) so
   existing installs pick up the new bank.

## Adding new questions

Two paths:

**(a) One-off question** — Append directly to the topic's bank file. No code
change required. Bump the service-worker cache version if you want existing
installs to refetch immediately.

**(b) Bulk / parametric questions** — Use `scripts/gen_questions.py`. The
generator is the source of truth for ~1,000 of the questions: it merges any
hand-curated entries already in `data/<topic>.json`, then layers on new
conceptual MC plus parametric numeric/MC questions whose answers are
computed in Python (no manual arithmetic errors). Run:

```bash
python3 scripts/gen_questions.py     # rewrites data/<topic>.json
python3 scripts/validate_questions.py # schema + duplicate-id check
```

To add new parametric templates, edit the relevant `gen_<topic>` function:
parameters draw from `RNG = random.Random(20260518)` (fixed seed → reproducible
output). When you change templates, re-run both scripts before committing.

## Avoiding the "correct-answer-is-longest" bias

MC writing has a well-known failure mode: candidates spot the correct answer
by length alone because authors over-qualify the correct option while
distractors stay terse. `scripts/rebalance_mc.py` audits and rebalances
option lengths after the generator runs:

```bash
python3 scripts/gen_questions.py
python3 scripts/rebalance_mc.py        # ⟵ run this after the generator
python3 scripts/audit_mc_length.py     # confirm bias is ≤ 5% at the 1.3× threshold
```

How it works:
- Trims long correct answers at natural breakpoints (em-dash, semicolon,
  parenthetical, last-comma).
- Pads short options with universal hedging phrases (e.g., "(in practice)",
  "— broadly speaking") drawn from a shared bank. Phrases apply to BOTH
  correct and distractors so qualifier presence doesn't itself signal the
  answer.
- Skips short formula-style questions (e.g., CAPM, Gordon growth) — those
  are visually clean as math expressions and shouldn't be padded with prose.
- Skips already-balanced questions (bias ratio inside 0.75×–1.30×).

If you hand-edit choice text, run the audit script afterwards.

## Modes & scoring

Defined in `js/app.js`:

- **Practice** — untimed, single-question feedback, no question cap.
- **Timed** — 90s per question, 10-question session.
- **Exam** — 90s per question, 10-question session, full breakdown at end.

Progress (`answered`, `correct`, `perTopic`) is persisted in `localStorage`
under `ibprep.state.v1`. The "Reset Progress" quick action clears it.

## Generating icons

Edit `scripts/gen_icons.py` and run:

```bash
python3 scripts/gen_icons.py
```

This (re)writes `icons/icon-{180,192,512}.png` plus a maskable variant. Don't
hand-edit the PNGs.

## Conventions

- Currency in question prompts: USD, no thousands separators inside numeric
  answers (`1690`, not `1,690`).
- Percentages: pass plain percent values for `"numeric"` questions (`6.7`,
  not `0.067`) and set `"unit": "%"`.
- Multiple-choice options should be **mutually exclusive**. If two options
  are both technically defensible, rewrite the question — IB candidates are
  trained to dig into edge cases.
- Explanations should show the working, not just the answer.

## Deployment ideas

- **GitHub Pages**: easiest; push to `main`, enable Pages, point to root.
- **Vercel/Netlify**: drag-and-drop the folder, instant HTTPS.
- **Cloudflare Pages**: also drag-and-drop.

Any static host works because there's no backend. Once served over HTTPS,
iPhone Safari will offer full PWA installation including offline mode.

## Things NOT to do

- Don't introduce a framework (React, Vue, etc.) without a strong reason —
  the no-build setup is a feature.
- Don't add tracking / analytics SDKs unless explicitly requested.
- Don't ship secrets in client code (there's no backend; everything here is
  public).
- Don't break the question schema; `js/app.js` parses it directly.

## Known limitations / future work

- No spaced-repetition algorithm yet (questions are randomly shuffled).
- No bookmarking or "flag for review" feature.
- No charts / graphics inside questions; if added, keep them in inline SVG.
- No LBO module yet — natural next addition given the source book's scope.
- No dark/light toggle (the design is dark-only by intent).
