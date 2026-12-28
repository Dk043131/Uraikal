# Uraikal (உரைகல்) — India's touchstone for welfare policy

> **Test the scheme before it tests the people.**

*Uraikal* (உரைகல்) is the Tamil word for the **touchstone** — the dark stone once used to test whether gold was genuine. **Uraikal** does the same for a proposed government welfare scheme before launch: simulate it on a synthetic population of India and surface **beneficiaries reached, excluded eligible citizens (Type I error), annual fiscal cost, leakage, admin overhead, and progressivity** — all live, offline, and with zero personal data.

> **Important Disclaimer — Synthetic Estimates Only:**
> Uraikal contains **no real personal data (zero PII)**. All state and union-territory parameters are **illustrative census-style weights** (not official Census of India, MoSPI, PLFS, NFHS, or SECC statistics). All beneficiary counts, exclusion rates, fiscal costs, and leakage figures are **simulated estimates from synthetic microdata** and must never be cited as official statistics.

![Uraikal dashboard — excluded eligible first](docs/screenshots/01-hero-kpis.png)

![India tile map](docs/screenshots/02-india-tile-map.png)

[Watch the demo video](docs/uraikal-demo.mp4) — full walkthrough with voiceover and subtitles.

---

## 60-Second Demo Script for SIH Judges

Rehearse directly with [`index.html`](index.html) open offline (default seed `#2026`, `60,000` synthetic adults):

| Time | Action on Screen | What You Say |
| :--- | :--- | :--- |
| **0:00 – 0:10** | Point to the **Uraikal (உரைகல்)** masthead & amber synthetic-data badge. | *"Every year, welfare schemes launch without a pre-flight test — costing crores in leakage or quietly excluding eligible families. Uraikal is India's touchstone for welfare policy: test the scheme before it tests the people. Zero personal data, 100% offline, inspired by BharatSim."* |
| **0:10 – 0:25** | Default **Women Farmers DBT** preset is loaded. Point at **Excluded Eligible** (KPI #1) and the **Excluded Eligible by Cause** card, then drag **Missing document** or **Overall Barrier Multiplier** (`1.0×` → `0.5×`). | *"This simulates a ₹2,000/mo rural women farmers transfer across all 28 states and 8 UTs using 60,000 weighted synthetic adults (~93.8 Cr adult frame). At baseline, 1.53 Cr eligible women are excluded — split across missing documents (52.6 L), failed auth (37.6 L), dormant/unbanked accounts (35.1 L), and distance/awareness (27.7 L). Cut any barrier — without changing a single rupee of eligibility — and millions are immediately reached."* |
| **0:25 – 0:40** | Click **Compare A vs B** in the header (Scheme B defaults to **Universal Farmers Support**). Point to the **Overlap Bar** & switch Map selector to **Compare: Δ Beneficiaries**. | *"Policy makers rarely choose yes or no — they choose A versus B. Uraikal runs both schemes on the exact same synthetic adults: zero noise. Here, switching to ₹500/mo universal farmers support reaches ~11.6 Cr more adults at ~₹1.0L Cr lower annual cost — while reducing Bottom-40% progressivity by ~6.3 pp. Every trade-off is visible."* |
| **0:40 – 0:52** | Click **Quintiles** chart tab (or switch Preset to **Youth Student Stipend**), then click **Uttar Pradesh** or **Tamil Nadu** on the India tile map. | *"Look at the Quintiles tab: Uraikal catches inclusion error and regressive incidence immediately. Clicking any of the 36 states or UTs drills the entire dashboard down to that state's illustrative numbers."* |
| **0:52 – 1:00** | Click **Policy Brief** → show the single-page A4 sheet → mention **CSV/JSON** & `uraikal.py`. | *"One click exports a printable A4 policy brief with diagnostics and disclaimers — and our Python CLI `uraikal.py` reproduces every exact digit from the same seed. Test first, launch fairly."* |

---

## Features Built

- **Zero-dependency, 100% offline dashboard ([`index.html`](index.html))**: Double-click to open via `file://` — no server, no CDN, no internet connection, no npm/pip packages.
- **All 28 States + 8 Union Territories (36 jurisdictions)**: Accurate, collision-free 9×9 India cartogram tile map with hover tooltips, click-to-drilldown, sortable/searchable state table, and region filters.
- **Stratified weighted synthetic population**: `60,000` synthetic adults by default (selectable `30k / 60k / 120k`), with a `120`-agent minimum floor per small state/UT so Lakshadweep, Ladakh, and Sikkim stay statistically stable while national aggregates scale to an illustrative ~93.8 Cr adult cohort (~139.1 Cr total illustrative frame).
- **Rich policy levers**:
  - 6 target groups (`Women Farmers`, `Farmers`, `Students (18+)`, `Elderly (60+)`, `Women`, `All Adults`)
  - 6 illustrative archetype presets + custom scheme naming
  - **Residence filter**: `All` | `Rural only` | `Urban only`
  - **Age-band levers**: `Min Age` and `Max Age` (18–85)
  - **Monthly HH Income Cap** slider (`₹5,000`–`₹1,00,000`) + **Universal (No cap)** toggle
  - **Monthly Benefit Amount** (`₹200`–`₹5,000`), **Baseline Leakage %**, **Admin Overhead %**
  - **Exclusion by Cause (4 mutually exclusive levers, `0%`–`25%` each)** + **Overall Barrier Multiplier** (`0.0×`–`2.0×`):
    - **Missing document** (default `5.0%`)
    - **Failed authentication** (default `3.5%`)
    - **Dormant / unbanked account** (default `3.5%`)
    - **Distance / awareness** (default `2.6%`)
    - Dedicated **Excluded Eligible by Cause** stacked/horizontal SVG chart + table (`Count`, `% of Excluded`, `% of Eligible`, `Base Rate`, plus A vs B deltas in Compare mode); **Excluded Eligible** is KPI #1.
- **Scheme Comparison Mode (`A vs B`)**: Evaluates both schemes on the exact same synthetic cohort (deterministic counterfactual), with KPI deltas, diverging state map (`Δ Beneficiaries`, `Δ Cost`), population overlap bar (`Both`, `A only`, `B only`, `Neither`), and grouped quintile chart.
- **4 pure-SVG analytical charts**: `Rupee Flow` (₹-per-₹100 breakdown), `Income Quintiles` (Q1–Q5 progressivity), `Top 10 States`, and live `Sensitivity Sweep` (Leakage → Cost / Overall Barrier → Excluded).
- **One-page printable A4 Policy Brief**: In-app preview modal, `window.print()` `@media print` A4 stylesheet, standalone brief HTML export (now including the excluded-by-cause chart & table), plus CSV (with per-state cause counts & shares) and JSON downloads.
- **Exact Python CLI parity ([`uraikal.py`](uraikal.py))**: Pure Python 3 standard library. Identical 32-bit `Mulberry32` PRNG, identical `STATES` table, identical Box-Muller normal generator, identical weighted quintiles, and identical fiscal/exclusion equations.

---

## Quick Start

### 1. Open the Offline Dashboard
Double-click [`index.html`](index.html) or run:
```bash
open index.html
```

### 2. Run the Python CLI (`uraikal.py`, zero pip installs)
```bash
# Default run (Women Farmers DBT, seed 2026, 60,000 synthetic adults)
python3 uraikal.py

# Show all 36 states/UTs
python3 uraikal.py --states

# Compare Scheme A vs Scheme B on the exact same synthetic cohort
python3 uraikal.py --preset women_farmers_dbt --compare-preset universal_farmers

# Custom levers: rural elderly pension in Tamil Nadu, lower missing-doc & auth barriers
python3 uraikal.py --group elderly --min-age 60 --residence rural --amount 1500 \
  --income-cap 15000 --excl-doc 2.0 --excl-auth 1.5 --excl-bank 2.0 --excl-dist 1.0 --state TN

# Compare Scheme A vs Scheme B with different exclusion-cause assumptions
python3 uraikal.py --compare-preset universal_farmers --b-excl-doc 2.0 --b-excl-bank 5.0

# Export CSV, standalone printable A4 Policy Brief HTML, and machine-readable JSON
python3 uraikal.py --compare-preset old_age_pension \
  --export-csv out_states.csv \
  --export-brief out_brief.html

python3 uraikal.py --json --preset youth_stipend > out_youth.json

# Inspect illustrative archetypes and all 36 state/UT weights
python3 uraikal.py --list-presets
python3 uraikal.py --list-states
```

---

## Methodology & Equations

| Component | Formula / Design |
| :--- | :--- |
| **PRNG & Parity** | 32-bit unsigned **Mulberry32** PRNG with identical integer arithmetic in Python and JavaScript. Same `--seed` produces identical synthetic adults and identical numbers across CLI and dashboard. |
| **Stratification** | Largest-remainder integer allocation across 36 jurisdictions with `min = 120` agents per state/UT. Each agent in state *s* carries expansion weight $w_s = (\text{adult\_pop}_s) / n_s$. |
| **Eligibility** | `group_match && residence_match && (min_age <= age <= max_age) && (income_cap == 0 || hh_income <= income_cap)` |
| **Exclusion by Cause (Type I Error)** | Each agent's latent `barrier_u ∈ [0, 1)` maps to one of 4 equal fixed cause lanes (`doc`, `auth`, `bank`, `dist`) with `lane_u ∈ [0, 1)`. Excluded under that single cause iff `lane_u < 4 × min(0.25, rate_c × risk_scale)`, where `risk_scale = (digitalIdGap_s × rural_factor × income_factor / 0.15) × barrier_mult`. Mutually exclusive (zero double-counting), cause counts sum exactly to total excluded, and each lever moves only its own cause. Default base rates (`5.0% / 3.5% / 3.5% / 2.6%`) keep default Women Farmers DBT at ~`1.53 Cr` excluded and ~`8.93 Cr` beneficiaries (`₹2,43,876 Cr/yr` gross). |
| **Direct Benefit (Annual)** | `beneficiaries × monthly_amount × 12` |
| **Leakage (Annual)** | `direct_benefit × min(0.60, (base_leakage_pct / 100) × leakageRisk_s)` (population-weighted mean of `leakageRisk_s` ≈ `0.993`). |
| **Admin Overhead (Annual)** | `(direct_benefit + leakage) × (admin_pct / 100)` |
| **Gross Fiscal Cost** | `direct_benefit + leakage + admin` |
| **Progressivity** | Weighted national household-income quintiles (`Q1` poorest 20% to `Q5` richest 20%). Bottom-40% share = share of direct benefit rupees reaching `Q1 + Q2`. |

---

## Prior Art, Naming & Ethics

- **Naming:** *Uraikal* (உரைகல்) was chosen on 2026-12-26 by Deepak (suggested by Claude in the Claude app) to replace earlier working names *BharatSim* and *YojanaSim*.
- **Prior Art Credit:** **BharatSim** (Ashoka University + Thoughtworks) pioneered open-source synthetic populations for India (originally built for epidemiological/disease modelling). Uraikal independently adapts the synthetic-population concept to offline, pre-launch welfare-scheme policy simulation.
- **Privacy by Design:** Zero Aadhaar numbers, zero survey microdata, zero PII, zero backend telemetry.

## Honest Limitations & Roadmap

1. **Illustrative marginals:** Current state/UT weights are hand-tuned illustrative census-style values. Future calibration can ingest published, aggregated Census/PLFS/NFHS summary tables without storing personal data.
2. **Static cross-section:** Models one annual snapshot without multi-year demographic aging, migration, or macroeconomic/inflation feedback.
3. **No behavioural response:** Does not yet model labour-supply shifts, local price changes, or partial voluntary take-up.
4. **Definition of "Farmers":** Models adults engaged in cultivation/agricultural work rather than solely titled landowners.

---

## Files in This Folder

- [`index.html`](index.html) — Self-contained, offline policy simulator dashboard + one-page A4 brief exporter
- [`uraikal.py`](uraikal.py) — Zero-dependency Python 3 simulation engine, CLI, CSV/JSON/HTML-brief exporter
- [`README.md`](README.md) — Documentation, methodology, disclaimers, and 60-second SIH judge demo script
- [`ANTIGRAVITY_PROMPT.md`](ANTIGRAVITY_PROMPT.md) — Original project brief and priorities
