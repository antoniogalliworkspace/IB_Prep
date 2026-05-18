"""Generate the question banks for IB Prep.

Strategy:
  - Preserve every hand-curated question already in `data/<topic>.json` so the
    existing reviewed content stays intact.
  - Layer on:
       1. Additional hand-curated MC questions (one-off, conceptual).
       2. Parametric numeric generators (same template, different numbers) —
          answers are computed in Python, no manual arithmetic errors.
       3. Parametric MC generators where the correct answer and three
          plausible distractors are all derived from the inputs.

Run:
    python3 scripts/gen_questions.py

Total target: ~1000 questions across 7 topics.
"""

import json
import os
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

RNG = random.Random(20260518)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def mc(qid, diff, prompt, choices, answer_idx, explanation, ref):
    return {
        "id": qid,
        "difficulty": diff,
        "type": "mc",
        "prompt": prompt,
        "choices": list(choices),
        "answer": answer_idx,
        "explanation": explanation,
        "reference": ref,
    }


def num(qid, diff, prompt, answer, tolerance, unit, explanation, ref):
    q = {
        "id": qid,
        "difficulty": diff,
        "type": "numeric",
        "prompt": prompt,
        "answer": round(answer, 4) if isinstance(answer, float) else answer,
        "tolerance": tolerance,
        "explanation": explanation,
        "reference": ref,
    }
    if unit:
        q["unit"] = unit
    return q


def shuffled_mc(qid, diff, prompt, correct, distractors, explanation, ref, fmt=str):
    """Build an MC with one correct answer and 3 distractors, randomly placed.

    The choices are formatted via `fmt`. The explanation should already
    reference the correct numeric/textual answer; the index is computed here.
    """
    pool = [(correct, True)] + [(d, False) for d in distractors]
    RNG.shuffle(pool)
    choices = [fmt(v) for v, _ in pool]
    answer_idx = next(i for i, (_, is_c) in enumerate(pool) if is_c)
    return mc(qid, diff, prompt, choices, answer_idx, explanation, ref)


def pct(x, decimals=1):
    return f"{x:.{decimals}f}%"


def usd(x, decimals=0):
    return f"${x:,.{decimals}f}"


def usd_m(x, decimals=0):
    return f"${x:,.{decimals}f}m"


def load_existing(path):
    if not path.exists():
        return []
    with open(path) as f:
        return json.load(f).get("questions", [])


def write_bank(topic_id, questions):
    path = DATA / f"{topic_id}.json"
    payload = {"topic": topic_id, "questions": questions}
    with open(path, "w") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"{path.name}: {len(questions)} questions")


def perturb(value, kind="general"):
    """Return three plausible distractors for a numeric answer."""
    if kind == "pct":
        ds = sorted({round(value + d, 1) for d in (-1.5, -0.7, 0.6, 1.4, 2.1) if abs(d) > 1e-9})
        RNG.shuffle(ds)
        return ds[:3]
    if kind == "money":
        spreads = [-0.18, -0.10, 0.12, 0.22, 0.30]
        return [round(value * (1 + s), 0) for s in RNG.sample(spreads, 3)]
    if kind == "beta":
        ds = [round(value + d, 2) for d in (-0.25, -0.10, 0.12, 0.22)]
        return RNG.sample(ds, 3)
    # general
    ds = [round(value * (1 + s), 2) for s in (-0.20, -0.08, 0.10, 0.25)]
    return RNG.sample(ds, 3)


# ---------------------------------------------------------------------------
# Topic generators
# ---------------------------------------------------------------------------

# ----------------------------- CORPORATE FINANCE ---------------------------
def gen_corporate_finance(existing):
    out = list(existing)
    seen_ids = {q["id"] for q in out}

    def add(q):
        if q["id"] not in seen_ids:
            out.append(q)
            seen_ids.add(q["id"])

    # ----- Conceptual MC additions -----
    concepts = [
        ("Which is NOT typically considered part of a company's capital structure for WACC?",
         ["Common equity", "Long-term debt", "Preferred stock", "Accounts payable"], 3,
         "Operating liabilities like AP are part of working capital, not the firm's capital structure. Capital sources = debt, equity, preferred."),
        ("If a firm raises capital but cannot beat its cost of capital, value creation is:",
         ["Always positive", "Always negative", "Zero or negative", "Independent of returns earned"], 2,
         "Value is created only when returns on invested capital exceed WACC; otherwise capital is destroyed."),
        ("Which is the most appropriate measure of operating profitability for cross-sector comparisons in capital-intensive industries?",
         ["Net Income", "Gross Profit", "EBITDA", "EBIT after non-recurring items"], 2,
         "EBITDA normalizes for D&A and capital-structure differences."),
        ("Which one will INCREASE Free Cash Flow to the Firm, all else equal?",
         ["A rise in CapEx", "A rise in working capital", "A rise in non-cash D&A (tax shield)", "A rise in interest expense"], 2,
         "Higher D&A creates a tax shield that increases after-tax FCFF. Interest expense doesn't affect FCFF (it does affect FCFE)."),
        ("Which best describes the trade-off theory of capital structure?",
         ["More debt always lowers WACC indefinitely",
          "Tax shield benefits of debt vs. financial-distress costs determine optimal leverage",
          "Capital structure is irrelevant in all worlds",
          "Equity is always cheaper than debt"], 1,
         "Trade-off theory: optimal leverage balances tax shield against expected distress/agency costs."),
        ("A levered firm's cost of equity, relative to its unlevered counterpart, is:",
         ["Higher because equity holders bear residual claim on a leveraged base",
          "Lower because debt reduces risk",
          "Identical",
          "Unrelated to leverage"], 0,
         "Leverage amplifies equity-holder risk; cost of equity rises with leverage (MM Prop II)."),
        ("Pecking-order theory predicts firms prefer to fund investment using:",
         ["External equity, then external debt, then internal cash",
          "Internal cash, then debt, then equity (issued last due to adverse-selection costs)",
          "Equity in all cases",
          "Whichever is cheapest in a given quarter"], 1,
         "Pecking order (Myers/Majluf): firms use retained earnings first, then debt, then equity, to avoid adverse-selection costs."),
        ("Which line item is generally INCLUDED in Net Debt?",
         ["Customer deposits", "Operating lease liabilities (post ASC 842/IFRS 16, often)", "Inventory", "Goodwill"], 1,
         "Many practitioners include operating lease liabilities in net debt now that they're on-balance-sheet."),
        ("Which item is typically a 'cash equivalent' on the balance sheet?",
         ["3-year corporate bond holding", "Money-market funds with original maturity ≤ 90 days",
          "Mortgage receivable", "Customer prepayment"], 1,
         "Cash equivalents are highly liquid investments with original maturity ≤ 90 days."),
        ("The 'sustainable growth rate' g* approximates:",
         ["ROE × retention ratio",
          "Sales growth × dividend yield",
          "WACC − inflation",
          "Operating margin × asset turnover × leverage"], 0,
         "g* = ROE · b, where b is the retention ratio (1 − dividend payout)."),
        ("Operating leverage measures sensitivity of:",
         ["EBIT to changes in revenue, driven by fixed-cost intensity",
          "EPS to changes in interest rates",
          "FCF to working capital", "Net income to taxes"], 0,
         "DOL = %ΔEBIT / %ΔRevenue. Higher fixed costs → higher DOL."),
        ("Combined (total) leverage equals:",
         ["DOL + DFL", "DOL × DFL", "DFL / DOL", "DOL − DFL"], 1,
         "DTL = DOL · DFL = (%ΔEPS / %ΔRevenue)."),
        ("EBITDA−CapEx is sometimes used as a proxy for:",
         ["Free Cash Flow before working capital, taxes, and interest",
          "Operating Cash Flow", "Net Income", "Owners' Earnings"], 0,
         "EBITDA−CapEx approximates the cash a business produces from operations before WC and financing."),
        ("Which is a non-operating item typically excluded from operating NWC?",
         ["Accrued payroll", "Inventory", "Short-term debt (and current portion of LT debt)", "Accounts payable"], 2,
         "Short-term debt is part of financing/net debt, not operating NWC."),
        ("Pre-tax cost of debt is typically estimated using:",
         ["Coupon rate on the most recent bond issue",
          "Yield-to-maturity on outstanding bonds, or a synthetic rating spread + risk-free rate",
          "Net interest expense / total assets",
          "Effective tax rate × debt"], 1,
         "Cost of debt should reflect current market yields, not historical coupons. Use YTMs or synthetic spread methods."),
        ("Which is the standard market risk premium (ERP) construct?",
         ["Expected return on the market minus risk-free rate (forward-looking, often 5–6% in US)",
          "Historical CPI", "Treasury bill yield", "Levered beta times unlevered beta"], 0,
         "ERP = E(Rm) − Rf. Practitioners use historical realized premia or implied (DCF-derived) premia."),
        ("Why might bankers add a 'size premium' to small-cap cost of equity?",
         ["IRS requirement", "To capture documented historical excess returns of small caps (Banz/Fama-French)",
          "To reduce DCF complexity", "Always required by GAAP"], 1,
         "Many practitioners add a size premium (Ibbotson/Duff & Phelps tables) for smaller targets."),
        ("Levered FCF (FCFE) is typically discounted at:",
         ["WACC", "Pre-tax cost of debt", "Cost of equity", "Risk-free rate"], 2,
         "FCFE goes to equity holders; discount at cost of equity to derive equity value directly."),
        ("Which is true of dividend policy under Modigliani-Miller (no taxes/frictions)?",
         ["Dividend policy is irrelevant to firm value",
          "Higher dividends always lower firm value",
          "Dividends fully determine firm value",
          "Only payout ratio matters"], 0,
         "MM: in perfect markets, dividends and retained earnings are perfect substitutes; investors can replicate any payout."),
        ("Negative goodwill (bargain purchase) is:",
         ["Recognized as a deferred liability",
          "Recognized immediately in earnings on the acquisition date",
          "Amortized over 10 years",
          "Capitalized into intangibles"], 1,
         "Under ASC 805, negative goodwill (bargain purchase) is recognized as a gain in earnings on the acquisition date."),
    ]

    for i, (prompt, choices, ans, expl) in enumerate(concepts, start=21):
        diff = "medium" if i < 35 else "hard"
        add(mc(f"cf-{i:03d}", diff, prompt, choices, ans, expl,
               "Rosenbaum & Pearl, Ch. 1–3"))

    # ----- Parametric WACC questions -----
    qid = 100
    for _ in range(20):
        we = RNG.choice([0.3, 0.4, 0.5, 0.6, 0.7])
        wd = round(1 - we, 2)
        re = RNG.choice([0.08, 0.09, 0.10, 0.11, 0.12, 0.13])
        rd = RNG.choice([0.04, 0.05, 0.06, 0.07, 0.08])
        t = RNG.choice([0.20, 0.21, 0.25, 0.28])
        wacc = we * re + wd * rd * (1 - t)
        ans = round(wacc * 100, 1)
        add(num(
            f"cf-p{qid:03d}", "medium",
            f"A firm has equity at {we*100:.0f}% of capital with cost of equity {re*100:.0f}%, and debt at {wd*100:.0f}% with pre-tax cost {rd*100:.0f}%. Tax rate {t*100:.0f}%. What is WACC (% to one decimal)?",
            ans, 0.1, "%",
            f"WACC = {we:.2f}·{re*100:.0f}% + {wd:.2f}·{rd*100:.0f}%·(1−{t:.2f}) = {we*re*100:.2f}% + {wd*rd*(1-t)*100:.2f}% = {ans:.1f}%.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # ----- Parametric unlevered beta -----
    for _ in range(15):
        bl = round(RNG.uniform(0.8, 1.8), 2)
        de = RNG.choice([0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 1.0])
        t = RNG.choice([0.20, 0.25, 0.28])
        bu = bl / (1 + (1 - t) * de)
        ans = round(bu, 2)
        add(num(
            f"cf-p{qid:03d}", "medium",
            f"A peer has levered beta {bl}, D/E = {de}, tax rate {t*100:.0f}%. What is its unlevered beta (two decimals)?",
            ans, 0.03, None,
            f"βU = {bl} / [1 + (1 − {t:.2f}) · {de}] = {bl} / {1 + (1-t)*de:.4f} ≈ {ans}.",
            "Rosenbaum & Pearl, Ch. 3 — Hamada"
        ))
        qid += 1

    # ----- Parametric re-lever beta -----
    for _ in range(10):
        bu = round(RNG.uniform(0.6, 1.3), 2)
        de = RNG.choice([0.25, 0.4, 0.5, 0.6, 0.8, 1.0])
        t = RNG.choice([0.20, 0.25, 0.28])
        bl = bu * (1 + (1 - t) * de)
        ans = round(bl, 2)
        add(num(
            f"cf-p{qid:03d}", "hard",
            f"Average peer unlevered beta is {bu}. Target capital structure has D/E = {de}, tax rate {t*100:.0f}%. Re-lever beta for the target (two decimals).",
            ans, 0.03, None,
            f"βL = {bu} · [1 + (1 − {t:.2f}) · {de}] = {bu} · {1 + (1-t)*de:.4f} ≈ {ans}.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # ----- Parametric CAPM -----
    for _ in range(15):
        rf = RNG.choice([3.0, 3.5, 4.0, 4.25, 4.5])
        b = round(RNG.uniform(0.7, 1.6), 2)
        erp = RNG.choice([5.0, 5.5, 6.0])
        re = rf + b * erp
        ans = round(re, 1)
        add(num(
            f"cf-p{qid:03d}", "easy",
            f"CAPM cost of equity: Rf = {rf}%, β = {b}, ERP = {erp}%. Compute cost of equity (% to one decimal).",
            ans, 0.1, "%",
            f"Re = Rf + β·ERP = {rf} + {b}·{erp} = {ans}%.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # ----- Parametric after-tax cost of debt -----
    for _ in range(10):
        kd = RNG.choice([4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5])
        t = RNG.choice([0.20, 0.21, 0.25, 0.28])
        ans = round(kd * (1 - t), 1)
        add(num(
            f"cf-p{qid:03d}", "easy",
            f"Pre-tax cost of debt {kd}%, tax rate {t*100:.0f}%. After-tax cost of debt (% to one decimal)?",
            ans, 0.05, "%",
            f"Kd·(1−t) = {kd}% · {1-t:.2f} = {ans}%.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # ----- Parametric EV/Equity bridge -----
    for _ in range(15):
        ev = RNG.randint(500, 5000)
        debt = RNG.randint(50, ev // 3)
        cash = RNG.randint(10, max(20, debt // 2))
        pref = RNG.choice([0, 0, 25, 40, 60])
        mi = RNG.choice([0, 0, 10, 25, 40])
        equity = ev - debt - pref - mi + cash
        add(num(
            f"cf-p{qid:03d}", "easy",
            f"Enterprise Value = ${ev:,}; Total Debt = ${debt}; Preferred = ${pref}; Minority Interest = ${mi}; Cash = ${cash}. Compute equity value (whole $).",
            equity, 1, "$",
            f"Equity = EV − Debt − Preferred − MI + Cash = {ev} − {debt} − {pref} − {mi} + {cash} = {equity}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # ----- Parametric treasury stock method -----
    for _ in range(10):
        basic = RNG.choice([50, 75, 100, 120, 150, 200])
        opts = RNG.choice([4, 6, 8, 10, 12])
        strike = RNG.choice([10, 12, 15, 18, 20])
        price = strike + RNG.choice([4, 6, 8, 10, 12])
        proceeds = opts * strike
        repurch = proceeds / price
        diluted = round(basic + (opts - repurch), 1)
        add(num(
            f"cf-p{qid:03d}", "hard",
            f"Basic shares = {basic}m, share price = ${price}, options = {opts}m at strike ${strike}. Compute diluted share count under the treasury stock method (millions, one decimal).",
            diluted, 0.2, "m",
            f"Proceeds = {opts}·{strike} = ${proceeds}m. Shares repurchased = {proceeds}/{price} = {repurch:.2f}m. Net dilution = {opts} − {repurch:.2f} = {opts-repurch:.2f}m. Diluted = {basic} + {opts-repurch:.2f} ≈ {diluted}m.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # ----- Parametric tax shield value -----
    for _ in range(10):
        debt = RNG.choice([100, 200, 300, 500, 750, 1000])
        kd = RNG.choice([0.04, 0.05, 0.06])
        t = RNG.choice([0.20, 0.21, 0.25])
        annual_shield = debt * kd * t
        add(num(
            f"cf-p{qid:03d}", "medium",
            f"Debt outstanding = ${debt}. Pre-tax cost of debt {kd*100:.0f}%, tax rate {t*100:.0f}%. Annual interest tax shield (whole $)?",
            round(annual_shield, 0), 1, "$",
            f"Tax shield = D·Kd·t = {debt}·{kd:.2f}·{t:.2f} = ${annual_shield:.2f}.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # ----- Parametric NWC -----
    for _ in range(10):
        ar = RNG.randint(80, 300)
        inv = RNG.randint(50, 200)
        ap = RNG.randint(40, 200)
        accr = RNG.randint(20, 100)
        nwc = ar + inv - ap - accr
        add(num(
            f"cf-p{qid:03d}", "easy",
            f"AR = {ar}, Inventory = {inv}, AP = {ap}, Accrued expenses = {accr}. Compute operating Net Working Capital (whole $).",
            nwc, 1, "$",
            f"NWC = AR + Inv − AP − Accruals = {ar} + {inv} − {ap} − {accr} = {nwc}.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # ----- Parametric unlevered FCF -----
    for _ in range(15):
        ebit = RNG.randint(150, 1200)
        da = RNG.randint(20, ebit // 3)
        capex = RNG.randint(20, ebit // 2)
        dnwc = RNG.choice([-20, -10, 0, 10, 20, 30, 50])
        t = RNG.choice([0.20, 0.21, 0.25, 0.28])
        ufcf = ebit * (1 - t) + da - capex - dnwc
        add(num(
            f"cf-p{qid:03d}", "medium",
            f"EBIT = ${ebit}, D&A = ${da}, CapEx = ${capex}, ΔNWC = ${dnwc}, tax rate {t*100:.0f}%. Unlevered FCF (whole $)?",
            round(ufcf, 0), 2, "$",
            f"UFCF = EBIT·(1−t) + D&A − CapEx − ΔNWC = {ebit}·{1-t:.2f} + {da} − {capex} − ({dnwc}) = {ufcf:.0f}.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    return out


# ----------------------------- VALUATION -----------------------------------
def gen_valuation(existing):
    out = list(existing)
    seen_ids = {q["id"] for q in out}

    def add(q):
        if q["id"] not in seen_ids:
            out.append(q)
            seen_ids.add(q["id"])

    concepts = [
        ("In an IPO context, the 'IPO discount' typically refers to:",
         ["The discount investment bankers earn on syndicate fees",
          "The 10–20% gap between offer price and intrinsic / first-day fair value, intended to attract demand",
          "Reduced filing fees with the SEC",
          "A discount applied to the float vs. fully diluted shares"], 1,
         "Underwriters price IPOs at a discount to expected fair value to motivate institutional demand and ensure a successful first-day pop."),
        ("Which valuation method is most appropriate for an early-stage venture with no revenue?",
         ["DCF using 5-year projection", "Trading comps on P/E",
          "Scenario-weighted, milestone-based valuation or comparable-stage venture multiples",
          "Liquidation value"], 2,
         "Pre-revenue: traditional methods fail. Use staged/milestone-weighted DCF, venture comps by stage, or BSM real-options frameworks."),
        ("EV / (EBITDA − CapEx) is sometimes preferred to EV/EBITDA when:",
         ["Tax rates vary across peers",
          "Maintenance CapEx is large and varies across peers, so EBITDA can overstate cash generation",
          "EBITDA is volatile", "Companies have different fiscal year-ends"], 1,
         "EBITDA can flatter capital-intensive businesses. EBITDA − CapEx (or its proxies) bring you closer to true free cash flow."),
        ("Implied 'football field' construction order conventionally:",
         ["Trading comps and precedents at the bottom; DCF and 52-week range above",
          "DCF at the bottom, trading comps at the top",
          "Ordered by methodology recency",
          "Alphabetical"], 0,
         "Convention varies, but common practice puts methodology ranges in the chart with similar magnitudes adjacent; DCF often plotted with the widest range due to sensitivities."),
        ("A 'minority discount' applies when:",
         ["A controlling block is being acquired",
          "A non-controlling stake is being valued (often 15–30% discount to a control basis)",
          "The target has minority subsidiaries",
          "Synergies are quantified"], 1,
         "Minority discount reflects lack of control rights (vs. a control benchmark). The inverse of a control premium."),
        ("Discount for Lack of Marketability (DLOM) applies most to:",
         ["Highly liquid large-cap public stocks",
          "Restricted stock, private-company equity, and illiquid positions",
          "Sovereign bonds",
          "ETFs"], 1,
         "DLOM (typically 15–35%) reflects the friction in converting an asset to cash; relevant for private and restricted positions."),
        ("Which is the strongest argument AGAINST relying primarily on Comparable Companies Analysis for a unique business?",
         ["Multiples are too easy to compute",
          "True comparables may not exist; idiosyncratic margins, growth, and end-markets break the comparability premise",
          "Comps are too volatile day-to-day",
          "Multiples don't reflect debt"], 1,
         "Comps demand a peer set; for highly differentiated businesses (e.g., dominant network effects, novel category) no clean comp exists."),
        ("Which best describes the 'BUC' acronym in deal valuation?",
         ["Basic underwriting cost",
          "Bid Up to Compete — a buyer's willingness to pay reflecting strategic value",
          "Bargain Unit Conversion",
          "Backstop Underwriter Commitment"], 1,
         "BUC reflects the gap between standalone value and bidder's strategic willingness-to-pay (synergies, defensive value)."),
        ("Forward vs. trailing multiples: forward multiples are usually:",
         ["Higher because earnings will fall",
          "Lower (mechanically) when earnings grow, since the denominator is larger",
          "Identical",
          "Always negative"], 1,
         "For growing businesses, forward earnings > trailing → forward multiples compress."),
        ("Why are bankers cautious with 'normalized' EBITDA based on management adjustments?",
         ["Management has incentives to inflate adjustments; bankers stress-test add-backs",
          "Auditors forbid adjustments",
          "Adjustments are illegal",
          "They always reduce EBITDA"], 0,
         "Management add-backs can be aggressive. IB analysts independently verify and often haircut."),
        ("In valuing cyclical businesses, which approach is often most defensible?",
         ["Spot-year multiples", "Mid-cycle EBITDA × normalized multiple",
          "Peak-year only", "Trough-year only"], 1,
         "Cyclicals deserve normalization to mid-cycle to avoid mispricing the peak or trough."),
        ("Conglomerate discount can be addressed via:",
         ["Sum-of-the-parts valuation, with potential spin-off catalysts",
          "Higher tax rates", "Increased D&A", "Buying back debt"], 0,
         "SOTP isolates segment-level value and supports activist arguments for spin-offs / break-ups."),
        ("Which is a STRENGTH of trading comps?",
         ["They incorporate control premia automatically",
          "They reflect current market sentiment and are easy to update in real time",
          "They are intrinsic and free of market noise",
          "They directly value synergies"], 1,
         "Comps are market-driven, transparent, and update with the tape — but they import current sentiment whether warranted or not."),
        ("Which is a WEAKNESS of precedent transactions?",
         ["Data is hard to find for private deals; market conditions and synergies at each deal differ widely",
          "They incorporate control premia",
          "They use closed deal values",
          "They are too forward-looking"], 0,
         "Precedents suffer from limited disclosure (especially private targets), stale market context, and idiosyncratic synergy mixes."),
        ("Which is conceptually closest to a DCF result?",
         ["Trading comps", "Precedent transactions",
          "An LBO floor valuation (based on a sponsor's required IRR)",
          "Book value"], 2,
         "LBO models start from a target IRR (typically 20–25%) and solve for the entry price the sponsor can pay — providing a 'floor' anchored to required returns, analogous to a DCF discounted at the buyer's cost of capital."),
    ]
    for i, (prompt, choices, ans, expl) in enumerate(concepts, start=16):
        diff = "medium" if i < 27 else "hard"
        add(mc(f"v-{i:03d}", diff, prompt, choices, ans, expl,
               "Rosenbaum & Pearl, Ch. 1–2"))

    qid = 100

    # Control premium computation
    for _ in range(15):
        unaffected = RNG.choice([20, 25, 30, 35, 40, 45, 50, 60, 75])
        prem_pct = RNG.choice([15, 20, 25, 30, 35, 40, 45, 50])
        deal_price = round(unaffected * (1 + prem_pct / 100), 2)
        add(num(
            f"v-p{qid:03d}", "easy",
            f"Target unaffected share price = ${unaffected}. Deal price = ${deal_price}. Control premium (% whole)?",
            prem_pct, 0.5, "%",
            f"Premium = (${deal_price}/${unaffected} − 1) · 100 = {prem_pct}%.",
            "Rosenbaum & Pearl, Ch. 2"
        ))
        qid += 1

    # Implied EV from multiple
    for _ in range(20):
        ebitda = RNG.choice([50, 80, 100, 150, 200, 250, 300, 500])
        mult = RNG.choice([6.0, 7.0, 7.5, 8.0, 8.5, 9.0, 10.0, 11.0, 12.0])
        ev = ebitda * mult
        add(num(
            f"v-p{qid:03d}", "easy",
            f"LTM EBITDA = ${ebitda}m. Peer median EV/EBITDA = {mult}x. Implied Enterprise Value ($m, whole)?",
            int(ev), 1, "$m",
            f"EV = {mult} · {ebitda} = {ev:.0f}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # Implied equity value from multiple + bridge
    for _ in range(20):
        ebitda = RNG.choice([100, 150, 200, 250, 300, 400, 500])
        mult = RNG.choice([7.0, 8.0, 8.5, 9.0, 9.5, 10.0])
        debt = RNG.choice([50, 100, 150, 200, 300, 400])
        cash = RNG.choice([20, 40, 60, 80, 100])
        ev = ebitda * mult
        equity = ev - debt + cash
        add(num(
            f"v-p{qid:03d}", "medium",
            f"LTM EBITDA = ${ebitda}m; peer median EV/EBITDA = {mult}x. Debt = ${debt}m, cash = ${cash}m. Implied equity value ($m, whole)?",
            int(equity), 1, "$m",
            f"EV = {mult}·{ebitda} = {ev:.0f}. Equity = EV − net debt = {ev:.0f} − {debt} + {cash} = {equity:.0f}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # P/E to price
    for _ in range(15):
        eps = round(RNG.uniform(1.0, 8.0), 2)
        pe = RNG.choice([8, 10, 12, 14, 15, 18, 20, 22, 25])
        price = round(eps * pe, 2)
        add(num(
            f"v-p{qid:03d}", "easy",
            f"Company EPS = ${eps}, peer median P/E = {pe}x. Implied share price ($ to two decimals)?",
            price, 0.05, "$",
            f"Price = EPS · P/E = {eps} · {pe} = ${price}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # EV/Sales implied EV
    for _ in range(15):
        rev = RNG.choice([200, 400, 600, 800, 1000, 1500, 2500])
        mult = RNG.choice([1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0])
        ev = rev * mult
        add(num(
            f"v-p{qid:03d}", "easy",
            f"Revenue = ${rev}m. Peer median EV/Revenue = {mult}x. Implied EV ($m, whole)?",
            int(ev), 1, "$m",
            f"EV = {mult}·{rev} = {ev:.0f}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # Implied price per share
    for _ in range(15):
        ebitda = RNG.choice([200, 300, 400, 500])
        mult = RNG.choice([7.5, 8.5, 9.5, 10.5])
        net_debt = RNG.choice([100, 200, 400, 600])
        shares = RNG.choice([50, 80, 100, 150])
        ev = ebitda * mult
        equity = ev - net_debt
        price = round(equity / shares, 2)
        add(num(
            f"v-p{qid:03d}", "hard",
            f"EBITDA = ${ebitda}m. Apply {mult}x EV/EBITDA. Net debt = ${net_debt}m. Diluted shares = {shares}m. Implied price per share ($ two decimals)?",
            price, 0.05, "$",
            f"EV = {mult}·{ebitda} = {ev:.0f}. Equity = {ev:.0f} − {net_debt} = {equity:.0f}. Price = {equity:.0f}/{shares} = ${price}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # SOTP — two segments
    for _ in range(10):
        e1 = RNG.choice([100, 150, 200])
        m1 = RNG.choice([7, 8, 9, 10])
        e2 = RNG.choice([50, 80, 100, 150])
        m2 = RNG.choice([5, 6, 7, 8])
        ev = e1 * m1 + e2 * m2
        add(num(
            f"v-p{qid:03d}", "medium",
            f"SOTP: Segment 1 EBITDA ${e1}m × {m1}x; Segment 2 EBITDA ${e2}m × {m2}x. Combined EV ($m, whole)?",
            int(ev), 1, "$m",
            f"EV = {e1}·{m1} + {e2}·{m2} = {e1*m1} + {e2*m2} = {ev:.0f}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # EV/EBIT multiples
    for _ in range(10):
        ebit = RNG.choice([80, 120, 180, 240, 320])
        mult = RNG.choice([10, 12, 14, 15, 18, 20])
        ev = ebit * mult
        add(num(
            f"v-p{qid:03d}", "medium",
            f"EBIT = ${ebit}m, peer EV/EBIT = {mult}x. Implied EV ($m)?",
            int(ev), 1, "$m",
            f"EV = {mult}·{ebit} = {ev:.0f}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    return out


# ----------------------------- M&A -----------------------------------------
def gen_ma(existing):
    out = list(existing)
    seen_ids = {q["id"] for q in out}

    def add(q):
        if q["id"] not in seen_ids:
            out.append(q)
            seen_ids.add(q["id"])

    concepts = [
        ("In an M&A auction, a 'stalking horse' bidder is:",
         ["The bidder with no chance of winning",
          "An initial bidder whose offer sets the floor in a 363 (bankruptcy) sale or structured auction",
          "The financial advisor",
          "A regulatory observer"], 1,
         "Stalking-horse bid sets the minimum price in a court-supervised auction, usually with bid protection (break fee + expense reimbursement)."),
        ("A 'fairness opinion' is delivered by:",
         ["The buyer's CFO", "The target's board attorney",
          "An independent investment bank advising the target's board", "The SEC"], 2,
         "Fairness opinions are produced by an investment bank to support the board's fiduciary duties; they opine on whether the deal consideration is fair from a financial point of view."),
        ("Reverse termination fee is paid when:",
         ["The buyer walks away (often financing failure, regulatory denial)",
          "The target walks away", "Either party walks away", "Always at closing"], 0,
         "Reverse termination fees protect the target if the buyer fails to close (financing, regulatory)."),
        ("Which of the following is typically a 'forward-looking' synergy?",
         ["Headcount reduction announced day 1",
          "Cross-selling revenue uplift expected by year 3 from combined product portfolio",
          "Closing duplicate corporate offices",
          "Renegotiating procurement immediately"], 1,
         "Revenue synergies (cross-sell, new bundles) typically take 2–3 years and are higher risk than cost synergies."),
        ("'Bear hug' refers to:",
         ["A friendly letter to the board with a public premium offer that pressures the board to engage",
          "A hostile tender offer", "A leveraged buyout", "A spin-off"], 0,
         "Bear hug = a public, premium offer designed to force the board to engage publicly. Less aggressive than a tender, more aggressive than a private approach."),
        ("'No-shop' provision in a merger agreement:",
         ["Allows active solicitation for 60 days",
          "Prohibits the target from soliciting alternative proposals, with a fiduciary out for unsolicited superior proposals",
          "Allows the buyer to walk", "Triggers a tender offer"], 1,
         "No-shop bars active solicitation but typically permits the board to consider unsolicited superior proposals, then match or accept."),
        ("'Material Adverse Change' (MAC) clauses are interpreted by courts:",
         ["Liberally in favor of buyers",
          "Narrowly — the buyer bears a heavy burden to invoke MAC absent a durationally significant, target-specific impact",
          "As a no-cost out for buyers",
          "Identically to forecast misses"], 1,
         "Delaware courts (e.g., Akorn v. Fresenius, Hexion v. Huntsman) have set a high bar for MAC: must be material, durationally significant, and not merely a short-term miss."),
        ("'Earn-out' structure is most useful when:",
         ["Valuation is certain and risk is low",
          "Seller and buyer disagree on future performance — earn-out bridges the gap by tying portion of consideration to milestones",
          "Buyer is paying entirely in stock",
          "Target has no working capital"], 1,
         "Earn-outs share risk on uncertain forecasts; common in life sciences, tech, and growth-stage M&A."),
        ("'Reverse triangular merger' is preferred because:",
         ["It's the only structure regulators approve",
          "Target survives as a subsidiary, preserving its contracts, licenses, and tax attributes",
          "It avoids any shareholder vote",
          "It always qualifies as tax-free"], 1,
         "RTM = newly-formed subsidiary merges into target, with target surviving. Preserves target's third-party contracts and operating continuity."),
        ("Antitrust review threshold in the US (HSR) is triggered primarily by:",
         ["Deal size relative to market cap",
          "Transaction value above the threshold and size-of-parties tests (revised annually by FTC)",
          "Geographic overlap only",
          "Cash vs. stock consideration"], 1,
         "HSR thresholds are tested at announcement; filings cause a 30-day waiting period absent a Second Request."),
        ("'Tracking stock' issuance is used to:",
         ["Separate parent into two companies entirely",
          "Create equity that tracks the performance of a specific subsidiary without legal separation, often as a pre-spin step",
          "Repurchase shares", "Hedge currency exposure"], 1,
         "Tracking stocks separate financial exposure without legal separation; less common today but historically used (e.g., GM/EDS)."),
        ("In a cash-and-stock deal, the 'exchange ratio' is typically:",
         ["Fixed — number of acquirer shares per target share",
          "Floating — adjusts to keep deal value constant",
          "Either fixed or floating, often with a collar to limit volatility", "Set after closing"], 2,
         "Both fixed and floating exchange ratios exist; collars limit downside/upside if the acquirer's stock moves materially between announcement and close."),
        ("'Topping bid' is:",
         ["The initial bid in an auction",
          "A higher bid that emerges after a definitive agreement is signed, triggering matching rights or topping fees",
          "The lowest bid", "An advisory commitment"], 1,
         "Topping bid arrives post-signing and tests the no-shop / fiduciary-out and break-fee mechanics."),
        ("Two-step transaction in a friendly deal:",
         ["Tender offer first; back-end merger to squeeze out remaining holders (often via Section 251(h))",
          "Hostile bid only", "Spin-off then tender", "Tender then liquidation"], 0,
         "Two-step: tender offer (faster) + short-form back-end merger under DGCL 251(h) once 50% threshold is crossed."),
        ("Which structure best preserves the target's tax attributes (NOLs) for the buyer?",
         ["Asset purchase",
          "Tax-free reorganization (e.g., Section 368 reverse triangular)",
          "Stock purchase with 338(h)(10) election",
          "Distress sale via 363"], 1,
         "Tax-free reorgs (subject to continuity-of-interest tests) preserve NOLs subject to §382 limitations. Asset deals reset basis; 338(h)(10) is a deemed asset sale."),
        ("Toehold acquisition is:",
         ["Sponsoring a competitor's IPO",
          "An acquirer purchasing a stake (typically <5%) ahead of a takeover bid to build leverage",
          "Defensive merger", "Spin-off"], 1,
         "Toeholds reduce overall takeover cost and build influence; constrained by 13D filings and HSR thresholds."),
        ("Why might a buyer prefer a stock deal even if cash-rich?",
         ["Stock deals are always tax-free for sellers and let target shareholders defer gain via tax-free reorg structures (when qualified)",
          "Stock deals avoid HSR",
          "Stock deals always have higher accretion",
          "Stock deals avoid fairness opinions"], 0,
         "Tax-deferred treatment for target shareholders (under §368) is a key non-financial reason for stock deals, alongside risk-sharing and balance-sheet preservation."),
        ("LBO sponsors typically demand IRRs in the range of:",
         ["5–10%", "10–15%", "20–25%+", "40–60%"], 2,
         "Equity IRRs of 20–25%+ are the modern target range. Higher IRRs are sought in distressed and early-buyout."),
        ("LBO returns are driven by:",
         ["Multiple expansion only",
          "EBITDA growth, multiple expansion (or contraction), debt paydown, and entry leverage",
          "Synergies only", "Tax shield only"], 1,
         "Classic LBO return bridge isolates EBITDA growth (organic), multiple movement, and debt paydown contribution to IRR."),
        ("'Dividend recapitalization' allows an LBO sponsor to:",
         ["Sell the company quickly",
          "Issue new debt at the portfolio company and pay a special dividend to the sponsor, accelerating returns",
          "Convert debt into equity",
          "Reduce HSR review"], 1,
         "Div recaps strip out cash to LPs/GPs ahead of exit, but raise leverage and can stress the portfolio company."),
    ]
    for i, (prompt, choices, ans, expl) in enumerate(concepts, start=16):
        diff = "medium" if i < 27 else "hard"
        add(mc(f"ma-{i:03d}", diff, prompt, choices, ans, expl,
               "Rosenbaum & Pearl, Ch. 4–6"))

    qid = 100

    # Synergy NPV (perpetuity, no growth, no phase-in)
    for _ in range(15):
        synergy = RNG.choice([20, 30, 40, 50, 60, 80, 100, 120])
        t = RNG.choice([0.20, 0.21, 0.25])
        wacc = RNG.choice([0.07, 0.08, 0.09, 0.10])
        npv = synergy * (1 - t) / wacc
        add(num(
            f"ma-p{qid:03d}", "medium",
            f"Pre-tax cost synergies of ${synergy}m run-rate. Tax rate {t*100:.0f}%, WACC {wacc*100:.0f}%. Capitalize as a no-growth perpetuity. Synergy value ($m, whole)?",
            round(npv, 0), 5, "$m",
            f"After-tax = {synergy}·{1-t:.2f} = {synergy*(1-t):.1f}. PV = {synergy*(1-t):.1f} / {wacc:.2f} ≈ {npv:.0f}.",
            "Rosenbaum & Pearl, Ch. 6"
        ))
        qid += 1

    # Pro-forma EPS (cash deal)
    for _ in range(15):
        acq_ni = RNG.choice([200, 300, 400, 500])
        acq_sh = RNG.choice([50, 80, 100, 120])
        tgt_ni = RNG.choice([30, 50, 80, 100])
        deal = RNG.choice([400, 600, 800, 1000])
        kd = RNG.choice([0.04, 0.05, 0.06])
        t = RNG.choice([0.20, 0.25])
        after_tax_int = deal * kd * (1 - t)
        pf_ni = acq_ni + tgt_ni - after_tax_int
        pf_eps = round(pf_ni / acq_sh, 2)
        add(num(
            f"ma-p{qid:03d}", "hard",
            f"Acquirer NI = ${acq_ni}m, shares = {acq_sh}m. Target NI = ${tgt_ni}m. All-cash deal for ${deal}m funded with new debt at {kd*100:.0f}%; tax {t*100:.0f}%. Compute pro-forma EPS ($ two decimals).",
            pf_eps, 0.05, "$",
            f"After-tax interest = {deal}·{kd:.2f}·{1-t:.2f} = ${after_tax_int:.1f}m. PF NI = {acq_ni}+{tgt_ni}−{after_tax_int:.1f} = {pf_ni:.1f}. EPS = {pf_ni:.1f}/{acq_sh} = ${pf_eps:.2f}.",
            "Rosenbaum & Pearl, Ch. 6"
        ))
        qid += 1

    # Pro-forma EPS (stock deal)
    for _ in range(15):
        acq_ni = RNG.choice([200, 300, 400])
        acq_sh = RNG.choice([50, 80, 100])
        acq_pe = RNG.choice([15, 18, 20, 22])
        eps_old = acq_ni / acq_sh
        price = eps_old * acq_pe
        tgt_ni = RNG.choice([40, 60, 80])
        tgt_value = RNG.choice([400, 600, 800, 1000])
        new_sh = tgt_value / price
        pf_ni = acq_ni + tgt_ni
        pf_eps = round(pf_ni / (acq_sh + new_sh), 2)
        add(num(
            f"ma-p{qid:03d}", "hard",
            f"Acquirer NI = ${acq_ni}m, shares = {acq_sh}m, P/E = {acq_pe}x. All-stock acquisition: target NI = ${tgt_ni}m, deal value = ${tgt_value}m. Pro-forma EPS ($ two decimals)?",
            pf_eps, 0.05, "$",
            f"Acquirer price = EPS·P/E = ${eps_old:.2f}·{acq_pe} = ${price:.2f}. New shares = {tgt_value}/{price:.2f} = {new_sh:.2f}m. PF NI = {acq_ni}+{tgt_ni} = {pf_ni}. PF EPS = {pf_ni}/{acq_sh+new_sh:.2f} = ${pf_eps:.2f}.",
            "Rosenbaum & Pearl, Ch. 6"
        ))
        qid += 1

    # Goodwill calc
    for _ in range(15):
        price = RNG.choice([500, 750, 1000, 1500, 2000, 3000])
        book_eq = RNG.randint(int(price*0.2), int(price*0.5))
        write_up = RNG.choice([0, 50, 100, 150, 200])
        gw = price - book_eq - write_up
        add(num(
            f"ma-p{qid:03d}", "medium",
            f"Purchase price = ${price}m. Target book equity = ${book_eq}m. Identifiable intangibles written up by ${write_up}m. Compute goodwill ($m, whole).",
            gw, 1, "$m",
            f"Goodwill = Price − Book Equity − Write-ups = {price} − {book_eq} − {write_up} = {gw}.",
            "Rosenbaum & Pearl, Ch. 6"
        ))
        qid += 1

    # Premium paid
    for _ in range(15):
        u = RNG.choice([20, 25, 30, 40, 50, 60])
        prem = RNG.choice([15, 20, 25, 30, 35, 40])
        offer = round(u * (1 + prem/100), 2)
        add(num(
            f"ma-p{qid:03d}", "easy",
            f"Unaffected price ${u}, offer ${offer}. Premium (% whole)?",
            prem, 0.5, "%",
            f"({offer}/{u}−1)·100 = {prem}%.",
            "Rosenbaum & Pearl, Ch. 2"
        ))
        qid += 1

    # Exchange ratio
    for _ in range(15):
        offer_price = RNG.choice([40, 50, 60, 75, 100])
        acq_price = RNG.choice([20, 25, 30, 40, 50])
        ratio = round(offer_price / acq_price, 3)
        add(num(
            f"ma-p{qid:03d}", "medium",
            f"All-stock deal: implied target value per share = ${offer_price}; acquirer share price = ${acq_price}. Exchange ratio (three decimals)?",
            ratio, 0.01, None,
            f"Exchange ratio = {offer_price}/{acq_price} = {ratio}.",
            "Rosenbaum & Pearl, Ch. 6"
        ))
        qid += 1

    # Earnings yield vs after-tax cost of debt (decision)
    for _ in range(10):
        tgt_pe = RNG.choice([10, 12, 14, 16, 18, 20, 22, 25])
        ey = round(100 / tgt_pe, 2)
        kd = RNG.choice([4, 5, 6, 7, 8])
        t = RNG.choice([0.20, 0.25])
        atc = round(kd * (1 - t), 2)
        verdict = "Accretive" if ey > atc else "Dilutive"
        opts = ["Accretive", "Dilutive", "Neutral", "Indeterminate without share count"]
        ans_idx = opts.index(verdict)
        add(mc(
            f"ma-p{qid:03d}", "medium",
            f"All-cash, all-debt deal. Target P/E = {tgt_pe}x (earnings yield = {ey:.2f}%). Acquirer's pre-tax cost of new debt = {kd}%, tax = {t*100:.0f}% (after-tax = {atc:.2f}%). Day-1 EPS impact?",
            opts, ans_idx,
            f"Accretive if target earnings yield ({ey:.2f}%) > after-tax cost of debt ({atc:.2f}%); else dilutive. Here: {verdict.lower()}.",
            "Rosenbaum & Pearl, Ch. 6"
        ))
        qid += 1

    return out


# ----------------------------- DCF -----------------------------------------
def gen_dcf(existing):
    out = list(existing)
    seen_ids = {q["id"] for q in out}

    def add(q):
        if q["id"] not in seen_ids:
            out.append(q)
            seen_ids.add(q["id"])

    concepts = [
        ("In a DCF, why is using a NORMALIZED tax rate often preferred over the effective rate?",
         ["Effective rates can fluctuate with one-time items; normalized aligns with steady-state",
          "GAAP requires it", "It always yields higher NPV", "Normalized rates are zero"], 0,
         "Effective rates may include credits, settlements, or jurisdictional mix. A normalized marginal rate is more representative."),
        ("Negative working-capital changes (a release of cash) in a DCF are:",
         ["Subtracted from FCF", "Added to FCF (cash inflow)", "Ignored", "Capitalized"], 1,
         "Cash released from working capital is an inflow; sign convention is to subtract Δ NWC, so a negative Δ ADDS to FCF."),
        ("Why is the EXIT multiple method often cross-checked against Gordon growth?",
         ["GAAP rule", "Each method has different sensitivities; consistency check on implied long-term assumptions",
          "Exit multiples are more accurate", "Gordon growth is illegal"], 1,
         "Cross-checking exposes implied growth in exit multiples and implied multiples in Gordon TVs."),
        ("Implied perpetual growth from an exit multiple is computed as:",
         ["g = WACC − (FCFn+1 / TV)",
          "g = WACC + FCFn / TV",
          "g = (WACC · TV − FCFn+1) / (TV + FCFn+1)",
          "g = WACC / multiple"], 0,
         "From TV = FCFn+1/(WACC−g), solve g = WACC − FCFn+1/TV."),
        ("WACC inputs that should be on a MARKET-VALUE basis include:",
         ["Equity (market cap), debt (market price), and tax rate (marginal)",
          "Book equity only", "Book debt only", "Book everything"], 0,
         "WACC weights reflect market values. Book values may be used as proxies when market is unavailable."),
        ("Adjusted Present Value (APV) separates:",
         ["Tax credits and rebates",
          "Operating value (at unlevered cost of capital) from financing-side effects (tax shields, distress costs)",
          "Revenue from costs", "FCF from CapEx"], 1,
         "APV is preferred when capital structure changes materially over the forecast (e.g., LBOs)."),
        ("A DCF assumes:",
         ["Cash flows are riskless", "The present value of all expected future cash flows equals intrinsic value",
          "Earnings = cash flows", "Markets are inefficient"], 1,
         "Core DCF premise: intrinsic value is the discounted present value of expected future cash flows at a risk-adjusted rate."),
        ("Why use unlevered FCF over levered FCF in most IB DCFs?",
         ["Higher valuations", "Separates operating performance from capital-structure choices, simpler to model",
          "Avoids tax adjustments", "Required by SEC"], 1,
         "Unlevered DCFs are capital-structure-neutral; equity value is bridged from EV at the end."),
        ("Beta of debt is sometimes incorporated when:",
         ["Debt is risk-free", "Debt is risky (high-yield) and the assumption of zero beta of debt over-estimates β_E",
          "WACC is below cost of debt", "FCFs are unlevered"], 1,
         "For high-yield issuers, ignoring β_D understates unlevered beta and overstates re-levered cost of equity."),
        ("Two-stage DCF with explicit projection then perpetuity is appropriate when:",
         ["Steady state is reached after the explicit forecast horizon",
          "Growth is volatile forever", "Inflation is unknown", "Cash flows are negative throughout"], 0,
         "Two-stage assumes maturity / steady-state at the end of the forecast period — typical for established businesses."),
        ("Equity risk premium choice IMPACT on a DCF: a higher ERP causes:",
         ["Lower cost of equity, higher EV", "Higher cost of equity, higher WACC, lower EV",
          "No impact", "Lower terminal value only"], 1,
         "ERP feeds CAPM → cost of equity → WACC. Higher ERP → higher WACC → lower PVs → lower EV."),
        ("Real vs. nominal DCF: which is internally consistent?",
         ["Discount nominal cash flows at a real rate",
          "Discount nominal cash flows at a nominal rate, OR real at real — be consistent",
          "Discount any flow at any rate", "Use book rates always"], 1,
         "Inflation consistency: nominal FCF must be discounted at nominal WACC and vice versa."),
        ("Why is sensitivity to terminal growth rate g especially high?",
         ["TV is typically the majority of EV; small g changes alter TV/(WACC−g) materially",
          "Auditors require it", "Growth is hard to compute", "g cancels out"], 0,
         "Because TV dominates EV and (WACC−g) is in the denominator, a 50bps move in g can swing EV by 10–20%."),
        ("Why is CapEx often modeled as a function of revenue?",
         ["Tax rule",
          "Many businesses scale physical or technology investment with revenue growth",
          "It cancels with D&A", "Optional simplification only"], 1,
         "Linking CapEx to revenue (often via % of sales) keeps the model internally consistent with operating projections."),
        ("Reinvestment rate in steady state should approximately equal:",
         ["g · invested capital / NOPAT (or g / ROIC)",
          "WACC", "Net income", "Zero"], 0,
         "Steady-state reinvestment = g / ROIC. This anchors terminal value math to long-run growth and returns on capital."),
    ]
    for i, (prompt, choices, ans, expl) in enumerate(concepts, start=16):
        diff = "medium" if i < 26 else "hard"
        add(mc(f"dcf-{i:03d}", diff, prompt, choices, ans, expl,
               "Rosenbaum & Pearl, Ch. 3"))

    qid = 100

    # Gordon growth TV
    for _ in range(25):
        fcfn = RNG.choice([100, 120, 150, 180, 200, 250, 300, 400, 500])
        g = RNG.choice([0.02, 0.025, 0.03])
        wacc = RNG.choice([0.07, 0.08, 0.09, 0.10, 0.11])
        if wacc <= g:
            continue
        tv = fcfn * (1 + g) / (wacc - g)
        add(num(
            f"dcf-p{qid:03d}", "medium",
            f"Year-n FCF = ${fcfn}. Long-term growth g = {g*100:.1f}%, WACC = {wacc*100:.0f}%. Gordon growth TVn ($ whole)?",
            round(tv, 0), max(5, round(tv*0.005)), "$",
            f"TVn = {fcfn}·{1+g:.3f}/({wacc:.2f}−{g:.3f}) = {fcfn*(1+g):.2f}/{wacc-g:.4f} ≈ {tv:.0f}.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # Exit-multiple TV
    for _ in range(20):
        ebitda = RNG.choice([100, 150, 200, 300, 400, 500])
        mult = RNG.choice([6, 7, 8, 9, 10, 11, 12])
        tv = ebitda * mult
        add(num(
            f"dcf-p{qid:03d}", "easy",
            f"Terminal-year EBITDA = ${ebitda}. Exit multiple {mult}x. Terminal value ($ whole)?",
            tv, 1, "$",
            f"TV = {mult} · {ebitda} = {tv}.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # PV of single CF
    for _ in range(15):
        cf = RNG.choice([100, 200, 500, 1000, 1500, 2000])
        r = RNG.choice([0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.12])
        n = RNG.choice([1, 2, 3, 4, 5, 7, 10])
        pv = cf / (1 + r) ** n
        add(num(
            f"dcf-p{qid:03d}", "medium",
            f"PV of ${cf} received in year {n} at {r*100:.0f}% (whole $)?",
            round(pv, 0), max(2, round(pv*0.005)), "$",
            f"PV = {cf}/(1+{r:.2f})^{n} = {cf}/{(1+r)**n:.4f} ≈ {pv:.2f}.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # Multi-year DCF EV (5 yr explicit + TV)
    for _ in range(15):
        fcf1 = RNG.choice([80, 100, 120, 150])
        gr = RNG.choice([0.05, 0.06, 0.08])
        wacc = RNG.choice([0.08, 0.09, 0.10])
        g = 0.025
        flows = [fcf1 * (1 + gr) ** i for i in range(5)]
        pv = sum(f / (1 + wacc) ** (i + 1) for i, f in enumerate(flows))
        tv5 = flows[-1] * (1 + g) / (wacc - g)
        pv_tv = tv5 / (1 + wacc) ** 5
        ev = pv + pv_tv
        add(num(
            f"dcf-p{qid:03d}", "hard",
            f"5-year DCF: Y1 FCF ${fcf1}, growing {gr*100:.0f}% p.a. for 5 years. Terminal growth 2.5%, WACC {wacc*100:.0f}%. Implied EV ($ whole)?",
            round(ev, 0), max(20, round(ev*0.015)), "$",
            f"Y1–5 FCF: {[round(f,1) for f in flows]}. PV explicit ≈ {pv:.1f}. TV5 = {flows[-1]:.1f}·1.025/({wacc:.2f}−0.025) = {tv5:.1f}. PV(TV) = {tv5:.1f}/{(1+wacc)**5:.4f} ≈ {pv_tv:.1f}. EV ≈ {ev:.0f}.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # Annuity PV
    for _ in range(10):
        pmt = RNG.choice([50, 80, 100, 150, 200])
        r = RNG.choice([0.05, 0.06, 0.08, 0.10])
        n = RNG.choice([5, 7, 10, 15])
        pv = pmt * (1 - (1 + r) ** -n) / r
        add(num(
            f"dcf-p{qid:03d}", "medium",
            f"Annuity: ${pmt} per year for {n} years, discount rate {r*100:.0f}%. PV (whole $)?",
            round(pv, 0), max(5, round(pv*0.01)), "$",
            f"PV = {pmt} · [1 − (1+{r:.2f})^−{n}]/{r:.2f} = {pmt}·{(1 - (1+r)**-n)/r:.4f} ≈ {pv:.0f}.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # Implied g from exit multiple
    for _ in range(10):
        ebitda = RNG.choice([200, 300, 400])
        mult = RNG.choice([7, 8, 9, 10])
        wacc = RNG.choice([0.08, 0.09, 0.10])
        tv = ebitda * mult
        # Assume FCF in TV is some fraction of EBITDA — approximate
        fcfn1 = ebitda * 0.55  # rough conversion factor
        g_implied = wacc - fcfn1 / tv
        ans = round(g_implied * 100, 1)
        add(num(
            f"dcf-p{qid:03d}", "hard",
            f"Assume terminal-year EBITDA $1,000 generates FCF $550 (55% conversion). Exit at {mult}x. WACC {wacc*100:.0f}%. Implied perpetual g (% one decimal)?",
            round((wacc - 550/(1000*mult))*100, 1), 0.3, "%",
            f"TV = {mult}·EBITDA. g = WACC − FCFn+1/TV = {wacc*100:.0f}% − 55%/{mult} = {wacc*100:.0f}% − {55/mult:.2f}% ≈ {(wacc - 550/(1000*mult))*100:.1f}%.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # PV of TV alone (discount TV back)
    for _ in range(10):
        tv = RNG.choice([1500, 2000, 3000, 5000])
        wacc = RNG.choice([0.08, 0.09, 0.10, 0.11])
        n = RNG.choice([5, 7, 10])
        pv = tv / (1 + wacc) ** n
        add(num(
            f"dcf-p{qid:03d}", "medium",
            f"Terminal value at end of year {n} = ${tv}. WACC {wacc*100:.0f}%. PV today ($ whole)?",
            round(pv, 0), max(5, round(pv*0.01)), "$",
            f"PV = {tv}/(1+{wacc:.2f})^{n} = {tv}/{(1+wacc)**n:.4f} ≈ {pv:.0f}.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    # Mid-year vs end-year boost
    for _ in range(10):
        wacc = RNG.choice([0.08, 0.09, 0.10])
        boost = (1 + wacc) ** 0.5 - 1
        add(num(
            f"dcf-p{qid:03d}", "hard",
            f"At WACC {wacc*100:.0f}%, applying the mid-year convention boosts the present value of each FCF by approximately (% one decimal):",
            round(boost * 100, 1), 0.1, "%",
            f"PV mid-year vs end-year: PV multiplier = (1+r)^0.5 vs 1. Uplift = (1+{wacc:.2f})^0.5 − 1 ≈ {boost*100:.2f}%.",
            "Rosenbaum & Pearl, Ch. 3"
        ))
        qid += 1

    return out


# ----------------------------- COMPARABLES ---------------------------------
def gen_comps(existing):
    out = list(existing)
    seen_ids = {q["id"] for q in out}

    def add(q):
        if q["id"] not in seen_ids:
            out.append(q)
            seen_ids.add(q["id"])

    concepts = [
        ("LTM EBITDA includes:",
         ["Future projections", "Last 4 reported quarters of EBITDA, with appropriate adjustments",
          "Only the latest fiscal year", "Year-to-date only"], 1,
         "LTM rolls the most recent four quarters. Computed as FY EBITDA + YTD interim − prior-year YTD interim."),
        ("Median vs. mean in comps — which is more robust?",
         ["Mean (always uses more data)",
          "Median (less influenced by outliers; standard in IB practice)",
          "Mode", "First-quartile only"], 1,
         "IB convention favors median because peer sets often have a few outliers (illiquid micro-caps, distressed names)."),
        ("'Stub period' arises in comps when:",
         ["Multiples are seasonal",
          "The valuation date doesn't align with a fiscal-year end, requiring partial-year calculation",
          "Companies have different industries",
          "EBITDA is negative"], 1,
         "Stub-period math allocates interim performance proportionally to the valuation date."),
        ("Which is NOT a standard 'as-of' issue in comps?",
         ["Share count as of the most recent 10-Q/K",
          "Net debt as of the most recent balance sheet",
          "Market cap using the closing price on the valuation date",
          "Revenue using a 5-year forward forecast at valuation date"], 3,
         "Standard comps use trailing (LTM) and one-year-forward (NFY) figures — not 5-year forecasts."),
        ("Why is EV/EBITDA capital-structure-neutral?",
         ["Tax rates cancel out",
          "EV includes both debt and equity, and EBITDA precedes interest expense",
          "Multiples are normalized", "Both EV and EBITDA are zero in equilibrium"], 1,
         "EV captures total enterprise; EBITDA precedes financing costs. Both numerator and denominator are debt/equity neutral."),
        ("'Calendarization adjustment factor' for a Sept-30 fiscal year peer relative to a Dec-31 target uses:",
         ["3/12 of current year + 9/12 of prior year", "9/12 of current year + 3/12 of next year",
          "1/12", "Half each"], 1,
         "To shift a Sept-30 fiscal year to a Dec-31 basis, weight 9 months from the current period and 3 months from the next."),
        ("'NTM' (Next Twelve Months) differs from NFY (Next Fiscal Year) because:",
         ["NTM is exactly 12 months from valuation date (mixing current and next fiscal year), NFY is the next fiscal year as reported",
          "They are identical", "NTM is always longer", "NTM uses different accounting"], 0,
         "NTM rolls forward 12 months from today; NFY aligns to the company's fiscal year-end. Subtle but important."),
        ("Which sector typically uses EV/Subscriber as a primary multiple?",
         ["Industrial conglomerates", "Cable, telecom, and select consumer-subscription businesses",
          "Asset managers", "Oil & gas"], 1,
         "Per-unit multiples (per sub, per room, per bed) anchor valuation where capacity is the primary value driver."),
        ("Asset managers are best valued on:",
         ["EV/EBITDA",
          "P/E and % of AUM (Assets Under Management), with mix of fee streams",
          "P/B", "EV/Sales"], 1,
         "AM peers use P/E plus % of AUM, recognizing fee composition (management vs. performance fees)."),
        ("REITs are typically valued on:",
         ["P/E", "AFFO (Adjusted Funds from Operations) multiple, NAV, and cap rate",
          "EV/Revenue", "P/B"], 1,
         "Real estate metrics: FFO/AFFO multiples, NAV approach, and implied cap rates dominate REIT analysis."),
        ("Why do bankers SCREEN comps on size?",
         ["Smaller firms have higher betas",
          "Size affects multiples — micro-caps often trade at a discount; matching size improves comparability",
          "SEC filing requirements", "Audit costs"], 1,
         "Micro/small-cap discount is empirically observed; comparing similarly-sized firms enhances signal-to-noise."),
        ("Adjusted Market Cap concept in comps:",
         ["Market cap × beta",
          "Diluted market cap using treasury-stock method on options and as-if-converted on converts",
          "Market cap minus debt", "Tangible market cap"], 1,
         "Diluted market cap should reflect option dilution (treasury stock method) and convertible securities (if-converted)."),
        ("Which adjustment to EBITDA is most often debated?",
         ["Recurring rent expense addback", "Stock-based compensation addback",
          "Routine D&A addback", "Routine income tax"], 1,
         "SBC addback is hotly debated — many practitioners include it as a real economic cost; others add it back for cash-flow analysis. Be consistent."),
        ("Which is a TRUE statement about precedent transactions?",
         ["They show what a market-clearing public minority investor will pay",
          "They reveal what acquirers (strategic + financial) have paid for control",
          "They include only friendly deals", "They are always tax-free"], 1,
         "Precedents reflect control transactions — premium and synergy expectations embedded."),
        ("Operating-lease capitalization (legacy approach) added what to debt?",
         ["Future minimum lease payments (often capitalized at 6x or 8x rent)",
          "Inventory", "Goodwill", "Stock-based comp"], 0,
         "Pre-ASC 842, analysts capitalized rent at a multiple as a debt-equivalent. Now leases sit on the balance sheet directly."),
    ]
    for i, (prompt, choices, ans, expl) in enumerate(concepts, start=16):
        diff = "medium" if i < 26 else "hard"
        add(mc(f"co-{i:03d}", diff, prompt, choices, ans, expl,
               "Rosenbaum & Pearl, Ch. 1–2"))

    qid = 100

    # LTM computation
    for _ in range(20):
        fy = RNG.choice([200, 300, 400, 500, 600, 800, 1000])
        ytd = RNG.choice([200, 250, 300, 400, 500])
        ytd_prev = round(ytd * RNG.uniform(0.7, 0.95), 0)
        ltm = fy + ytd - ytd_prev
        add(num(
            f"co-p{qid:03d}", "easy",
            f"FY EBITDA = ${fy}, YTD = ${ytd}, prior-year YTD = ${int(ytd_prev)}. Compute LTM EBITDA (whole $).",
            int(ltm), 1, "$",
            f"LTM = FY + YTD − prior-year YTD = {fy} + {ytd} − {int(ytd_prev)} = {int(ltm)}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # EV bridge
    for _ in range(20):
        equity = RNG.randint(500, 8000)
        debt = RNG.randint(50, 2500)
        cash = RNG.randint(10, min(800, debt))
        pref = RNG.choice([0, 0, 50, 100])
        mi = RNG.choice([0, 0, 20, 50])
        ev = equity + debt + pref + mi - cash
        add(num(
            f"co-p{qid:03d}", "easy",
            f"Market cap ${equity}m, debt ${debt}m, cash ${cash}m, preferred ${pref}m, minority interest ${mi}m. Compute EV ($m, whole).",
            ev, 1, "$m",
            f"EV = Equity + Debt + Preferred + MI − Cash = {equity}+{debt}+{pref}+{mi}−{cash} = {ev}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # Median multiple
    for _ in range(15):
        peers = sorted(RNG.sample([6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 12.0], 5))
        median = peers[2]
        target_ebitda = RNG.choice([100, 200, 300, 500])
        ev = median * target_ebitda
        add(num(
            f"co-p{qid:03d}", "medium",
            f"Peer EV/EBITDA multiples: {peers}. Target EBITDA ${target_ebitda}m. Implied EV at MEDIAN ($m, whole)?",
            int(ev), 1, "$m",
            f"Median = {median}x. EV = {median}·{target_ebitda} = {ev:.0f}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # Implied EV at percentile (75th)
    for _ in range(10):
        peers = sorted(RNG.sample([6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0], 5))
        p75 = peers[3]
        ebitda = RNG.choice([100, 200, 300])
        ev = p75 * ebitda
        add(num(
            f"co-p{qid:03d}", "hard",
            f"Peer multiples: {peers}. Target EBITDA ${ebitda}m. Implied EV at the 75th percentile multiple ($m, whole)?",
            int(ev), 1, "$m",
            f"75th percentile (4th of 5) = {p75}x. EV = {p75}·{ebitda} = {ev:.0f}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # Implied price per share from comps
    for _ in range(15):
        ebitda = RNG.choice([100, 200, 300, 400])
        mult = RNG.choice([7.5, 8.0, 8.5, 9.0, 10.0])
        debt = RNG.choice([100, 200, 300])
        cash = RNG.choice([20, 50, 80])
        shares = RNG.choice([30, 50, 80, 100, 150])
        ev = ebitda * mult
        equity = ev - debt + cash
        price = round(equity / shares, 2)
        add(num(
            f"co-p{qid:03d}", "hard",
            f"EBITDA ${ebitda}m × {mult}x. Debt ${debt}m, cash ${cash}m. Diluted shares {shares}m. Implied price per share ($ two decimals)?",
            price, 0.05, "$",
            f"EV = {ev:.0f}. Equity = {ev:.0f} − {debt} + {cash} = {equity:.0f}. /{shares} = ${price:.2f}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # P/E to implied price
    for _ in range(15):
        ni = RNG.choice([50, 80, 100, 150, 200])
        sh = RNG.choice([20, 40, 50, 80, 100])
        eps = ni / sh
        pe = RNG.choice([12, 14, 15, 18, 20, 22])
        price = round(eps * pe, 2)
        add(num(
            f"co-p{qid:03d}", "medium",
            f"NI ${ni}m, shares {sh}m. Apply peer P/E {pe}x. Implied price per share ($ two decimals)?",
            price, 0.05, "$",
            f"EPS = {ni}/{sh} = ${eps:.2f}. Price = ${eps:.2f}·{pe} = ${price:.2f}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # Calendarization
    for _ in range(10):
        fy_curr = RNG.choice([100, 200, 300])
        fy_next = RNG.choice([110, 220, 330])
        # Sept fiscal year peer to calendar year
        cal = round(0.75 * fy_curr + 0.25 * fy_next, 1)
        add(num(
            f"co-p{qid:03d}", "hard",
            f"A peer has a Sept-30 fiscal year. Current-FY EBITDA ${fy_curr}m, next-FY EBITDA ${fy_next}m. Calendarize to a Dec-31 calendar year (9/12 current, 3/12 next) ($m, one decimal).",
            cal, 0.5, "$m",
            f"Cal = 9/12·{fy_curr} + 3/12·{fy_next} = {0.75*fy_curr:.1f} + {0.25*fy_next:.1f} = {cal}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    # EBITDA from EBIT + D&A
    for _ in range(10):
        ebit = RNG.choice([100, 200, 300, 500])
        da = RNG.choice([30, 50, 80, 120])
        ebitda = ebit + da
        add(num(
            f"co-p{qid:03d}", "easy",
            f"EBIT ${ebit}m, D&A ${da}m. Compute EBITDA ($m, whole).",
            ebitda, 1, "$m",
            f"EBITDA = EBIT + D&A = {ebit} + {da} = {ebitda}.",
            "Rosenbaum & Pearl, Ch. 1"
        ))
        qid += 1

    return out


# ----------------------------- MACRO ---------------------------------------
def gen_macro(existing):
    out = list(existing)
    seen_ids = {q["id"] for q in out}

    def add(q):
        if q["id"] not in seen_ids:
            out.append(q)
            seen_ids.add(q["id"])

    concepts = [
        ("'r-star' (r*) in monetary policy refers to:",
         ["Fed funds upper bound", "The neutral real interest rate consistent with potential GDP and 2% inflation",
          "Real prime rate", "Bond yields"], 1,
         "r* is the theoretical neutral real rate. FOMC participants publish their estimates; recent SEP estimates have ranged ~0.5–1.0%."),
        ("Phillips curve describes:",
         ["The trade-off between unemployment and inflation (often flatter in recent decades)",
          "GDP vs. capacity", "Bond yields vs. duration", "Wage vs. profit shares"], 0,
         "Classic Phillips curve relates labor-market slack to inflation. Empirically flatter post-1990s but reappeared in 2021–22."),
        ("Taylor Rule prescribes the policy rate based on:",
         ["Money supply only",
          "Inflation gap and output (unemployment) gap, with weights typically 0.5 each on each gap above neutral",
          "Fiscal deficit only", "Stock-market returns"], 1,
         "Taylor (1993): r = r* + π + 0.5(π−π*) + 0.5(output gap)."),
        ("Term premium on long-dated Treasuries is:",
         ["The excess yield demanded over the expected path of short rates, compensating for duration/uncertainty",
          "The coupon rate", "The convexity adjustment only", "The break-even inflation"], 0,
         "Term premium decomposition isolates risk-adjusted carry. ACM and KW models are the canonical estimates."),
        ("FRA-OIS spread widening signals:",
         ["Improving liquidity", "Funding stress in the banking system / dollar liquidity stress",
          "Slowing growth only", "Currency appreciation"], 1,
         "FRA-OIS gauges interbank funding stress; spiked during 2008, March 2020, and select stress episodes."),
        ("USD DXY index UPSIDE implications for emerging markets:",
         ["EM currencies appreciate",
          "EM USD-denominated debt service burdens rise; capital outflows pressure EM equities and currencies",
          "EM growth always accelerates", "No impact"], 1,
         "Strong dollar → tighter EM financial conditions, dollar funding stress, and FX pass-through inflation."),
        ("VIX is best described as:",
         ["Realized volatility over the past year",
          "Market-implied 30-day forward volatility for S&P 500 options",
          "Bond duration", "Real risk-free rate"], 1,
         "VIX is option-implied volatility, expressed as annualized 30-day standard deviation in S&P 500 returns."),
        ("Inverted yield curve mechanism:",
         ["Banks shrink NIM, lending tightens, demand weakens — historically precedes recession",
          "Wages rise", "Stocks rally", "USD weakens"], 0,
         "Curve inversion compresses bank NIM, tightens lending, and signals expected rate cuts (which the market only prices when growth/inflation slow)."),
        ("Quantitative Easing (QE) primarily affects:",
         ["Short rates only", "Term premia and long-end yields, balance-sheet composition, and risk-asset prices",
          "Fed funds rate only", "Currency only"], 1,
         "Empirical studies find QE lowers term premia and long yields, supporting risk assets via portfolio-rebalancing channels."),
        ("Output gap is:",
         ["Difference between actual and potential GDP, typically expressed as % of potential",
          "Capital expenditure", "Trade deficit", "Money supply growth"], 0,
         "Negative output gap = slack (below potential), positive = overheating. CBO and IMF publish estimates."),
        ("Which is the closest match for 'forward guidance'?",
         ["Central bank communication signaling the likely path of policy, conditional or calendar-based",
          "Interest rate level alone",
          "FX intervention",
          "Bank stress tests"], 0,
         "Forward guidance shapes expectations about future policy; can be Delphic (purely informational) or Odyssean (committal)."),
        ("Negative interest rate policy (NIRP) is associated with:",
         ["The Fed's traditional toolkit",
          "ECB, BOJ, Riksbank, SNB during the 2010s — encouraging lending and discouraging excess reserves",
          "Hyperinflation only",
          "Pegged currencies only"], 1,
         "NIRP charged commercial banks for reserves held at central banks; ECB only exited the negative deposit rate in 2022."),
        ("Stagflation refers to:",
         ["Strong growth + low inflation",
          "Low / negative growth + persistent high inflation",
          "Asset bubbles only",
          "Negative real rates only"], 1,
         "Stagflation = stagnant growth + elevated inflation (1970s benchmark). Difficult policy environment for central banks."),
        ("Cobweb model in markets describes:",
         ["Cyclical price overshooting where producers respond with lagged supply (agriculture, commodities)",
          "Currency pegs", "Yield curve dynamics", "Capital structure"], 0,
         "Cobweb: lagged supply response amplifies price cycles; analogous to capacity cycles in commodity markets."),
        ("Sovereign CDS spreads are best read as:",
         ["The market's pricing of sovereign default probability over a tenor (typically 5Y)",
          "Inflation expectations",
          "FX reserves",
          "Yield curve slope"], 0,
         "CDS spreads (bps p.a.) imply hazard rates and recovery assumptions; widely watched for sovereign stress (e.g., Italy, Argentina, Turkey)."),
        ("Money supply M2 includes:",
         ["Coins only",
          "Currency + checkable deposits + savings + small time deposits + retail money funds",
          "Bonds only",
          "M0 only"], 1,
         "M2 captures broader money including savings. Watched as one indicator of monetary conditions."),
        ("BREAKEVEN inflation rate from TIPS:",
         ["Nominal Treasury yield − TIPS real yield = market-implied inflation",
          "TIPS coupon only",
          "Headline CPI",
          "Real wages"], 0,
         "Breakevens are derived from the yield spread between nominal Treasuries and TIPS of similar maturities."),
        ("Curve STEEPENING typically signals:",
         ["Faster growth / inflation expectations / less aggressive future Fed cuts",
          "Imminent recession", "No information", "Bank consolidation"], 0,
         "Bear steepeners signal hot growth/inflation; bull steepeners often precede cycle troughs (front-end rallies)."),
        ("Real Estate cycle sensitivity to rates is:",
         ["Inversely strong — REIT NAVs and home affordability fall as rates rise",
          "Independent of rates",
          "Positively correlated", "Inflation-neutral"], 0,
         "Real estate is rate-sensitive via mortgage rates and cap-rate compression/widening."),
        ("Trade deficit + capital account surplus relationship:",
         ["A persistent current-account deficit must be financed by net capital inflows (capital surplus)",
          "Unrelated", "Always offset by gold reserves", "Reflects only goods trade"], 0,
         "Balance of payments identity: CA + KA + FA ≈ 0. Current-account deficits require capital-account inflows."),
        ("Carry trade involves:",
         ["Borrowing in low-yield currency, investing in higher-yield currency, capturing the yield differential",
          "Buying domestic stocks", "Arbitraging tax brackets", "Pegging currencies"], 0,
         "Carry trades are sensitive to volatility (VIX) and central-bank shifts — unwinds can be violent (e.g., JPY-funded carry collapses)."),
        ("Eurozone fragmentation risk shows up most in:",
         ["BTP-Bund spreads (Italian sovereign yield spread over Germany)",
          "EUR/USD only",
          "Stoxx 50",
          "ECB balance sheet"], 0,
         "Fragmentation = peripheral spreads widening vs. core. ECB created TPI in 2022 partly to address this."),
        ("China's policy easing typically transmits to global growth via:",
         ["FX manipulation only",
          "Credit impulse, commodity demand (iron ore, copper), and global trade flows",
          "Domestic tax cuts only",
          "M0 expansion"], 1,
         "China credit impulse leads global manufacturing cycles by 6–12 months historically."),
        ("Commodity supercycles are characterized by:",
         ["Sustained price uptrends driven by structural supply-demand imbalances (e.g., 1970s, 2003–08)",
          "Quarterly volatility only",
          "Currency pegs",
          "Tax policy only"], 0,
         "Supercycles reflect under-investment + structural demand (industrialization, energy transition)."),
        ("Energy transition implications for valuation:",
         ["Stranded-asset risk for fossil-fuel reserves; capex shift to clean energy; sectoral re-rating",
          "No impact",
          "Higher cost of equity for everything", "Pure tax issue"], 0,
         "Energy transition has reshaped sector capex, M&A, and discount rates (climate risk premia)."),
    ]
    for i, (prompt, choices, ans, expl) in enumerate(concepts, start=16):
        diff = "medium" if i < 30 else "hard"
        add(mc(f"ma-m-{i:03d}", diff, prompt, choices, ans, expl,
               "Macroeconomic indicators"))

    qid = 100

    # Real rate calc
    for _ in range(20):
        nom = RNG.choice([3.0, 3.5, 4.0, 4.5, 4.75, 5.0, 5.25, 5.5])
        infl = RNG.choice([1.5, 2.0, 2.5, 3.0, 3.5])
        ans = round(nom - infl, 2)
        add(num(
            f"ma-m-p{qid:03d}", "easy",
            f"Nominal policy rate {nom}%, core PCE inflation {infl}%. Approximate real rate (% one decimal)?",
            ans, 0.05, "%",
            f"Real ≈ Nominal − Inflation = {nom} − {infl} = {ans}%.",
            "Real vs. nominal rates"
        ))
        qid += 1

    # Implied breakeven
    for _ in range(15):
        nom = RNG.choice([3.5, 4.0, 4.5, 4.75])
        tips = RNG.choice([1.0, 1.5, 1.8, 2.0, 2.2])
        be = round(nom - tips, 2)
        add(num(
            f"ma-m-p{qid:03d}", "easy",
            f"10Y nominal Treasury yield = {nom}%. 10Y TIPS real yield = {tips}%. 10Y breakeven inflation (% two decimals)?",
            be, 0.05, "%",
            f"Breakeven = Nominal − TIPS = {nom} − {tips} = {be}%.",
            "TIPS breakevens"
        ))
        qid += 1

    # Yield curve slope sign + direction
    for _ in range(15):
        y2 = RNG.choice([3.5, 4.0, 4.5, 5.0])
        y10 = round(y2 + RNG.choice([-0.5, -0.3, -0.1, 0.1, 0.3, 0.5, 0.8]), 2)
        spread = round(y10 - y2, 2)
        ans = "Inverted" if spread < 0 else "Steep"
        opts = ["Inverted (recession signal)", "Steep (growth signal)", "Flat (transition)", "Cannot determine"]
        ans_idx = 0 if spread < -0.05 else (1 if spread > 0.10 else 2)
        add(mc(
            f"ma-m-p{qid:03d}", "medium",
            f"2Y yield = {y2}%, 10Y yield = {y10}%. Describe the slope (10Y − 2Y = {spread:+.2f}%).",
            opts, ans_idx,
            f"10Y − 2Y = {spread:+.2f}%. Negative spread = inverted (historical recession signal); positive = normal/steep.",
            "Yield curve"
        ))
        qid += 1

    # Sahm Rule trigger
    for _ in range(15):
        low_ur = RNG.choice([3.4, 3.5, 3.6, 3.7])
        delta = RNG.choice([0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
        current = round(low_ur + delta, 1)
        triggered = "Triggered" if delta >= 0.5 else "Not triggered"
        opts = ["Triggered (recession signal)", "Not triggered", "Cannot determine without inflation", "Sahm Rule does not apply"]
        ans_idx = 0 if delta >= 0.5 else 1
        add(mc(
            f"ma-m-p{qid:03d}", "medium",
            f"12-month low 3-month UR = {low_ur}%. Current 3-month UR = {current}%. Sahm Rule status?",
            opts, ans_idx,
            f"Δ = {delta:.1f}pp. Sahm threshold = 0.50pp. → {triggered}.",
            "Sahm Rule"
        ))
        qid += 1

    # ISM threshold sign
    for _ in range(10):
        ism = RNG.choice([42, 46, 48, 49, 50, 51, 53, 55, 58])
        opts = ["Expansion", "Contraction", "Neutral / threshold", "Cannot determine"]
        if ism > 50:
            ans_idx, ans = 0, "Expansion"
        elif ism < 50:
            ans_idx, ans = 1, "Contraction"
        else:
            ans_idx, ans = 2, "Neutral / threshold"
        add(mc(
            f"ma-m-p{qid:03d}", "easy",
            f"ISM Manufacturing PMI = {ism}. What does this signal?",
            opts, ans_idx,
            f"PMI {ism}: above 50 = expansion, below 50 = contraction, exactly 50 = threshold. → {ans}.",
            "ISM PMI"
        ))
        qid += 1

    # Carry trade simple yield diff
    for _ in range(10):
        high = RNG.choice([7.0, 8.0, 9.0, 11.0, 13.0])
        low = RNG.choice([0.5, 1.0, 1.5, 2.0])
        carry = round(high - low, 2)
        add(num(
            f"ma-m-p{qid:03d}", "easy",
            f"Funding currency yield = {low}%. Target currency yield = {high}%. Annualized carry (% one decimal)?",
            carry, 0.05, "%",
            f"Carry = {high} − {low} = {carry}%.",
            "FX carry trade"
        ))
        qid += 1

    # Duration of zero-coupon bond is its tenor
    for _ in range(10):
        n = RNG.choice([2, 3, 5, 7, 10, 15, 20])
        add(num(
            f"ma-m-p{qid:03d}", "medium",
            f"A zero-coupon bond has tenor {n} years. What is its Macaulay duration (years)?",
            n, 0.01, "y",
            f"Zero-coupon bonds have only one cash flow at maturity → duration = tenor = {n} years.",
            "Bond duration"
        ))
        qid += 1

    return out


# ----------------------------- MATH ----------------------------------------
def gen_math(existing):
    out = list(existing)
    seen_ids = {q["id"] for q in out}

    def add(q):
        if q["id"] not in seen_ids:
            out.append(q)
            seen_ids.add(q["id"])

    concepts = [
        ("Geometric vs. arithmetic mean of returns:",
         ["Geometric mean is always greater than arithmetic mean",
          "Geometric mean is the appropriate annualized return measure; equals arithmetic mean only when returns are constant",
          "They are always equal", "Geometric is meaningless for negative returns"], 1,
         "Arithmetic mean overstates compounded growth in volatile series. Use geometric (CAGR) for multi-period returns."),
        ("Variance vs. standard deviation:",
         ["Both are in the same units",
          "Variance is in squared units; standard deviation is the square root, in original units",
          "They are interchangeable", "Variance is unitless"], 1,
         "Standard deviation has the same units as the underlying variable, easier to interpret."),
        ("Correlation of 0 implies:",
         ["No relationship of any kind",
          "No LINEAR relationship; non-linear dependence may still exist",
          "Independence always",
          "Negative covariance"], 1,
         "Zero correlation rules out linear dependence; non-linear (e.g., quadratic) dependence is still possible."),
        ("Endogeneity in regression arises when:",
         ["X is correlated with the error term, biasing the coefficient",
          "Y is non-linear in X", "Sample size is small", "Variables are correlated with each other"], 0,
         "Endogeneity (omitted variables, simultaneity, measurement error) biases OLS estimates. Address via IV, fixed effects, or controls."),
        ("Instrumental variable must satisfy:",
         ["Relevance (correlated with endogenous regressor) and exogeneity (uncorrelated with error)",
          "Only normality", "Larger sample size", "Same units as Y"], 0,
         "IV requires relevance and validity (exclusion restriction). Often hard to find good instruments."),
        ("Multicollinearity in regression:",
         ["Biases the coefficients",
          "Inflates standard errors of correlated regressors but does not bias estimates",
          "Always makes R² = 1", "Improves prediction"], 1,
         "Multicollinearity makes individual coefficients imprecise (large SEs) but does not bias OLS estimates."),
        ("Type I error in hypothesis testing is:",
         ["Failing to reject a true null",
          "Rejecting a true null (false positive)",
          "Failing to reject a false null",
          "Accepting both hypotheses"], 1,
         "Type I = false positive (significance level α). Type II = false negative."),
        ("p-value of 0.03 means:",
         ["The null is 3% likely to be true",
          "Under the null, the probability of observing data this extreme or more is 3%",
          "The alternative is 97% likely", "Sample is too small"], 1,
         "p-values measure data extremity under the null, not posterior probability of the null."),
        ("Standardization (z-score) of X computes:",
         ["X / mean",
          "(X − mean) / standard deviation",
          "X × stdev", "X − median"], 1,
         "z = (X − μ)/σ. Mean 0, SD 1 transformation."),
        ("Two random variables with the same mean but different variances:",
         ["Are identical", "Have the same expected value but different dispersion",
          "Imply correlation = 1", "Always normally distributed"], 1,
         "Mean fixes center; variance describes spread. They are distinct moments."),
        ("Log returns are preferred over simple returns because:",
         ["Time-additive: log return over multiple periods = sum of single-period log returns",
          "Always larger", "Compatible with cash dividends", "Required by GAAP"], 0,
         "Log returns are time-additive and symmetric, easing multi-period and statistical analysis."),
        ("Skewness > 0 (right-skewed) implies:",
         ["Long right tail; mean > median",
          "Symmetric distribution", "Mean < median", "Mode > mean"], 0,
         "Positive skew = long right tail (e.g., income, asset returns post-crash). Mean is pulled to the right."),
        ("Kurtosis measures:",
         ["Skewness", "Tail-fatness — leptokurtic distributions have fatter tails than normal",
          "Mean only", "Median only"], 1,
         "Excess kurtosis > 0 means fatter tails (more extreme events) than the normal distribution. Equity returns are typically leptokurtic."),
        ("Bayes' Theorem updates:",
         ["Prior probability with new evidence to produce a posterior",
          "Standard error always",
          "Sample size always",
          "Type I error rate"], 0,
         "P(H|E) = P(E|H)·P(H)/P(E). Posterior = likelihood × prior / evidence."),
        ("Law of large numbers vs. CLT:",
         ["Both describe medians",
          "LLN: sample mean → population mean as n grows. CLT: distribution of sample mean → normal regardless of population (for large n)",
          "They are identical", "Only CLT requires independence"], 1,
         "LLN gives convergence in probability; CLT gives convergence in distribution to normal."),
    ]
    for i, (prompt, choices, ans, expl) in enumerate(concepts, start=16):
        diff = "medium" if i < 26 else "hard"
        add(mc(f"mt-{i:03d}", diff, prompt, choices, ans, expl,
               "Statistics / econometrics"))

    qid = 100

    # Mental arithmetic: integer products
    for _ in range(20):
        a = RNG.randint(11, 49)
        b = RNG.randint(11, 49)
        add(num(
            f"mt-p{qid:03d}", "easy",
            f"Mental math: {a} × {b} = ?",
            a * b, 0, None,
            f"{a}·{b} = {a*b}.",
            "Mental math"
        ))
        qid += 1

    # Rule of 72
    for _ in range(10):
        r = RNG.choice([3, 4, 5, 6, 7, 8, 9, 10, 12])
        ans = round(72 / r, 1)
        add(num(
            f"mt-p{qid:03d}", "easy",
            f"Rule of 72: at {r}% compounded annual return, how many years to double (one decimal)?",
            ans, 0.5, "y",
            f"72/{r} ≈ {ans}.",
            "Rule of 72"
        ))
        qid += 1

    # PV single CF
    for _ in range(15):
        cf = RNG.choice([500, 750, 1000, 2000, 5000, 10000])
        r = RNG.choice([0.04, 0.05, 0.06, 0.07, 0.08, 0.10, 0.12])
        n = RNG.choice([1, 2, 3, 5, 7, 10])
        pv = cf / (1 + r) ** n
        add(num(
            f"mt-p{qid:03d}", "medium",
            f"PV of ${cf} received in {n} years at {r*100:.0f}% (whole $)?",
            round(pv, 0), max(2, round(pv*0.005)), "$",
            f"{cf}/(1+{r:.2f})^{n} ≈ {pv:.2f}.",
            "TVM"
        ))
        qid += 1

    # IRR single CF
    for _ in range(15):
        r = RNG.choice([0.05, 0.06, 0.08, 0.10, 0.12, 0.15])
        n = RNG.choice([2, 3, 4, 5])
        principal = RNG.choice([100, 500, 1000])
        receive = round(principal * (1 + r) ** n, 0)
        ans = round(r * 100, 1)
        add(num(
            f"mt-p{qid:03d}", "medium",
            f"Pay ${principal} today and receive ${int(receive)} in {n} years (single inflow). IRR (% one decimal)?",
            ans, 0.5, "%",
            f"IRR = ({receive}/{principal})^(1/{n}) − 1 ≈ {ans}%.",
            "IRR"
        ))
        qid += 1

    # FV
    for _ in range(15):
        pv = RNG.choice([100, 500, 1000, 2500])
        r = RNG.choice([0.04, 0.05, 0.06, 0.08, 0.10])
        n = RNG.choice([3, 5, 10, 15, 20])
        fv = pv * (1 + r) ** n
        add(num(
            f"mt-p{qid:03d}", "medium",
            f"Future value of ${pv} after {n} years at {r*100:.0f}% (whole $)?",
            round(fv, 0), max(2, round(fv*0.005)), "$",
            f"FV = {pv}·(1+{r:.2f})^{n} ≈ {fv:.2f}.",
            "TVM"
        ))
        qid += 1

    # Duration approximation
    for _ in range(10):
        mod = RNG.choice([3.0, 4.5, 5.0, 6.0, 7.5, 8.0, 9.0])
        dy = RNG.choice([0.001, 0.0025, 0.005, 0.0075, 0.01])
        dp = -mod * dy * 100
        add(num(
            f"mt-p{qid:03d}", "hard",
            f"Modified duration {mod}. Yields rise {dy*10000:.0f} bps. Approximate % price change (one decimal)?",
            round(dp, 1), 0.1, "%",
            f"%ΔP ≈ −ModDur · Δy = −{mod}·{dy:.4f} = {dp:.2f}%.",
            "Duration"
        ))
        qid += 1

    # Vol scaling daily ↔ annual
    for _ in range(10):
        ann = RNG.choice([12, 15, 18, 20, 24, 30, 35])
        daily = ann / (252 ** 0.5)
        ans = round(daily, 2)
        add(num(
            f"mt-p{qid:03d}", "medium",
            f"Annual volatility {ann}%. Approximate daily volatility (% two decimals, 252 trading days)?",
            ans, 0.05, "%",
            f"σd = {ann}/√252 = {ann}/15.87 ≈ {ans}%.",
            "Volatility scaling"
        ))
        qid += 1

    # Portfolio variance — two-asset
    for _ in range(15):
        w1 = RNG.choice([0.3, 0.4, 0.5, 0.6, 0.7])
        w2 = round(1 - w1, 2)
        s1 = RNG.choice([0.10, 0.15, 0.20, 0.25])
        s2 = RNG.choice([0.15, 0.20, 0.25, 0.30, 0.40])
        rho = RNG.choice([-0.3, 0.0, 0.3, 0.5, 0.7])
        var = w1**2*s1**2 + w2**2*s2**2 + 2*w1*w2*rho*s1*s2
        sd = round(var ** 0.5 * 100, 2)
        add(num(
            f"mt-p{qid:03d}", "hard",
            f"Two-asset portfolio: w1={w1}, σ1={s1*100:.0f}%; w2={w2}, σ2={s2*100:.0f}%; ρ={rho}. Portfolio σ (% two decimals)?",
            sd, 0.2, "%",
            f"σ²p = {w1}²·{s1**2:.4f} + {w2}²·{s2**2:.4f} + 2·{w1}·{w2}·{rho}·{s1}·{s2} = {var:.4f}. σp = √{var:.4f} ≈ {sd}%.",
            "Portfolio variance"
        ))
        qid += 1

    # CAGR
    for _ in range(10):
        v0 = RNG.choice([100, 500, 1000])
        n = RNG.choice([3, 5, 7, 10])
        cagr = RNG.choice([0.05, 0.08, 0.10, 0.12, 0.15])
        vN = v0 * (1 + cagr) ** n
        ans = round(cagr * 100, 1)
        add(num(
            f"mt-p{qid:03d}", "medium",
            f"Value grows from ${v0} to ${round(vN, 2)} over {n} years. CAGR (% one decimal)?",
            ans, 0.3, "%",
            f"CAGR = ({vN:.2f}/{v0})^(1/{n}) − 1 ≈ {ans}%.",
            "CAGR"
        ))
        qid += 1

    # Standard normal probabilities (key z-values)
    for _ in range(10):
        z = RNG.choice([1.0, 1.28, 1.645, 1.96, 2.33, 2.58])
        # one-tail probability beyond z
        from math import erf, sqrt
        p = 1 - 0.5 * (1 + erf(z / sqrt(2)))
        ans = round(p * 100, 2)
        add(num(
            f"mt-p{qid:03d}", "hard",
            f"For a standard normal, P(Z > {z}) (% two decimals)?",
            ans, 0.5, "%",
            f"One-tail probability beyond z={z}. Using normal tables ≈ {ans}%.",
            "Standard normal"
        ))
        qid += 1

    # Sharpe ratio
    for _ in range(10):
        rp = RNG.choice([6, 8, 10, 12, 15])
        rf = RNG.choice([2, 3, 4, 5])
        sig = RNG.choice([10, 12, 15, 18, 20])
        sharpe = round((rp - rf) / sig, 2)
        add(num(
            f"mt-p{qid:03d}", "medium",
            f"Portfolio return {rp}%, risk-free {rf}%, σ {sig}%. Sharpe ratio (two decimals)?",
            sharpe, 0.05, None,
            f"Sharpe = ({rp}−{rf})/{sig} = {rp-rf}/{sig} ≈ {sharpe}.",
            "Sharpe ratio"
        ))
        qid += 1

    return out


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
GENERATORS = {
    "corporate-finance": gen_corporate_finance,
    "valuation":         gen_valuation,
    "ma":                gen_ma,
    "dcf":               gen_dcf,
    "comps":             gen_comps,
    "macro":             gen_macro,
    "math":              gen_math,
}


def main():
    total = 0
    for tid, gen in GENERATORS.items():
        existing = load_existing(DATA / f"{tid}.json")
        questions = gen(existing)
        # Ensure unique IDs
        ids = [q["id"] for q in questions]
        dup = [i for i in ids if ids.count(i) > 1]
        if dup:
            raise SystemExit(f"Duplicate IDs in {tid}: {set(dup)}")
        write_bank(tid, questions)
        total += len(questions)
    print(f"TOTAL: {total} questions across {len(GENERATORS)} topics")


if __name__ == "__main__":
    main()
