# IB Prep

A Progressive Web App for practicing **investment banking interview** technicals — built around the rigor of *Rosenbaum & Pearl*.

Covers seven topic banks:

- 🏛  Corporate Finance
- 💼 Valuation
- 🤝 M&A
- 📈 DCF
- 📊 Comparables Analysis
- 🌐 Macroeconomics
- 🧮 Math & Econometrics

Practice, Timed, and Exam modes. iOS-inspired glass UI. Works offline once installed.

## Run locally

```bash
python3 -m http.server 8765
# open http://localhost:8765
```

## Install on iPhone

1. Open the deployed URL in **Safari** (HTTPS required for PWA install).
2. Tap **Share → Add to Home Screen**.
3. Launch from the home screen — it runs full-screen like a native app.

## Hosting

Any static host works (GitHub Pages, Vercel, Netlify, Cloudflare Pages). No backend.

## Extending

See [`CLAUDE.md`](./CLAUDE.md) for the question schema, design system, and conventions.
