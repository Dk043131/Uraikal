# Uraikal (உரைகல்) — India's Touchstone for Welfare Policy

**Test the scheme before it tests the people.**

Uraikal is a welfare-scheme policy simulator for India. It rehearses a proposed
government scheme on a synthetic population *before* launch, so design flaws —
exclusion, leakage, fiscal surprises — are found on synthetic people, not real ones.

> **Honest disclaimer:** Uraikal contains **zero real personal data**. All state/UT
> weights are illustrative census-style parameters, **not** official Census of India,
> MoSPI, PLFS, NFHS, or SECC statistics. Every output is a simulated estimate for
> policy rehearsal — not an official statistic and not a prediction.

![Uraikal dashboard KPIs](docs/screenshots/01-hero-kpis.png)

## Why

Every year, welfare schemes worth lakhs of crores are launched in India — and only
after rollout do we learn who was excluded, where leakage happened, and what it
really cost. Uraikal makes those numbers visible at design time:

- **Beneficiaries reached** and **eligible people excluded** (Type-I error), and why
- **Fiscal cost** split into direct transfers vs. estimated leakage vs. admin overhead
- **State-by-state impact** across all 36 states/UTs on an India tile map
- **Income-quintile incidence** — does the money actually reach the poorest?
- **Scheme A vs. Scheme B** comparison on the exact same synthetic population
- **One-page policy brief** export for decision-makers, plus CSV/JSON

### Worked example

A ₹2,000/month rural women-farmers DBT (income cap ₹25,000) reaches an estimated
**8.93 crore beneficiaries** at **₹2,43,941 crore/year** gross — but **1.53 crore
eligible women are still excluded** by access/e-KYC barriers. That exclusion is
invisible in a budget speech. In Uraikal, it's the first number you see.

![India tile map](docs/screenshots/02-india-tile-map.png)

## Quickstart

No dependencies. No build step. Works fully offline.

### Dashboard (browser)

Open `index.html` in any modern browser — double-click it, or serve it:

```bash
python3 -m http.server 8765
# then visit http://127.0.0.1:8765/index.html
```

Move the sliders (benefit, income cap, leakage, admin, e-KYC barrier), switch
target groups and presets, toggle **Compare A vs B**, and export a policy brief.

### CLI (Python 3, standard library only)

```bash
python3 uraikal.py                                  # default: Women Farmers DBT
python3 uraikal.py --preset old_age_pension
python3 uraikal.py --group students --amount 1000 --residence rural
python3 uraikal.py --compare-preset universal_farmers
python3 uraikal.py --state TN --states
python3 uraikal.py --json
python3 uraikal.py --export-csv states.csv --export-brief brief.html
python3 uraikal.py --list-presets
python3 uraikal.py --list-states
python3 uraikal.py --help
```

The dashboard and CLI share the same model and the same seeded PRNG (Mulberry32,
seed `2026`), so they produce identical numbers for identical inputs.

## Features

- 60,000 synthetic adults (18–85) across all **28 states + 8 UTs**, seeded and reproducible
- 6 scheme presets: Women Farmers DBT, Universal Farmers Support, Old-Age Social
  Pension, Youth Student Stipend, Women Basic Transfer, Targeted Adult Floor
- 6 target groups, rural/urban filter, age band, income cap (or universal)
- Leakage, admin overhead, and access/e-KYC barrier modelling
- Exclusion analysis, quintile incidence, state tile map + sortable state table
- Scheme A vs. B comparison with overlap (both / A-only / B-only / neither)
- Policy-brief print/export, CSV and JSON export
- Input validation/clamping in both engines; unknown state codes error clearly
- Accessible controls (aria-labels), responsive layout, print stylesheet

![Scheme comparison](docs/screenshots/03-scheme-comparison.png)

## Architecture

| File | Role |
| --- | --- |
| `index.html` | Standalone dashboard — HTML/CSS/JS, zero dependencies, offline |
| `uraikal.py` | Python 3 stdlib simulation engine + CLI, exact PRNG parity with the dashboard |
| `tests/test_uraikal.py` | Stdlib `unittest` suite (core + CLI + exports) |
| `tests/check_dashboard.js` | Node check: extracts the dashboard core, asserts presets/edge cases/parity |
| `docs/screenshots/` | UI screenshots used in this README |

Both engines implement the same pipeline:

1. **Synthetic population** — stratified weighted agents per state/UT with age, sex,
   rural/urban, farmer/student status, household income, and an access-barrier draw.
2. **Eligibility** — target group, residence, age band, and income cap rules.
3. **Exclusion** — eligible agents are excluded with a probability driven by the
   state's digital-ID gap, rurality, income quintile, and the barrier multiplier.
4. **Fiscal accounting** — `direct = beneficiaries × amount × 12`;
   `leakage = direct × clamp(leakage% × state risk, 0, 60%)`;
   `admin = (direct + leakage) × admin%`; `gross = direct + leakage + admin`.

## Methodology, assumptions, and limits

- Population weights, incomes, and risk parameters are **illustrative**, chosen to be
  census-*style*, not fitted to official microdata. Treat outputs as relative
  comparisons between scheme designs, not absolute forecasts.
- Small states/UTs have few agents in a 60,000 sample, so their figures are noisier.
- Behavioural responses (labour supply, migration, take-up dynamics beyond the
  barrier model) are not modelled.
- Calibration against published Census/PLFS/NFHS summary tables and back-testing
  against a past scheme are the top roadmap items.

## Demo video

[Watch the demo video](docs/uraikal-demo.mp4) — full walkthrough with voiceover and subtitles.

## 60-second demo script

1. Open `index.html`. "This is Uraikal — test the scheme before it tests the people."
2. Default Women Farmers DBT: point at **8.93 Cr reached** vs. **1.53 Cr excluded**.
3. Drag the e-KYC barrier slider down — exclusion falls without changing eligibility.
4. Switch to **Compare A vs B** against Universal Farmers Support — same population,
   different trade-offs.
5. Click **Policy Brief** — one printable page for a decision-maker.
6. Close with the disclaimer: synthetic data, zero PII, rehearsal not prediction.

## Tests

```bash
python3 -m unittest discover -s tests -v   # Python core + CLI
node tests/check_dashboard.js              # dashboard core (Node, no deps)
```

## Prior art

[BharatSim](https://github.com/thoughtworks/bharatsim) (Ashoka University +
Thoughtworks) pioneered open-source synthetic-population modelling for India,
originally for epidemiological/disease modelling. Uraikal applies the idea to
welfare-scheme design and credits BharatSim as prior art.

## Contributing

Issues and pull requests are welcome — especially calibration data sources,
validation against past schemes, and accessibility improvements. Please keep the
zero-dependency, offline, seeded-reproducibility, and synthetic-data-disclaimer
properties intact, and run both test suites before submitting.

## License

MIT — see [LICENSE](LICENSE). Copyright © 2026 Deepak Kumar.

Built for the Smart India Hackathon.
