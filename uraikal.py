#!/usr/bin/env python3
"""
Uraikal (உரைகல்) — India's touchstone for welfare policy.
Tagline: "Test the scheme before it tests the people."

Pure-stdlib, zero-dependency, offline welfare-scheme microsimulation engine & CLI.
Uses stratified weighted synthetic adults (18-85) across all 28 Indian states and
8 union territories (36 jurisdictions) with exact PRNG parity with index.html.

IMPORTANT ETHICS & DATA NOTICE:
  - Contains NO real personal data (zero PII).
  - All state/UT weights are ILLUSTRATIVE census-style parameters, NOT official
    Census of India, MoSPI, PLFS, NFHS, or SECC statistics.
  - All outputs are simulated estimates from synthetic microdata.

Prior art credit:
  - BharatSim (Ashoka University + Thoughtworks) pioneered open-source synthetic
    populations for India (originally for epidemiological/disease modelling).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import json
import math
import sys
from typing import Any, Dict, List, Optional, Tuple

PROJECT_NAME = "Uraikal"
PROJECT_TAMIL = "உரைகல்"
TAGLINE = "Test the scheme before it tests the people."
ENGINE_VERSION = "2.0.0"
DEFAULT_SEED = 2026
DEFAULT_AGENTS = 60000
MIN_AGENTS_PER_STATE = 120

DISCLAIMER_SHORT = (
    "Illustrative simulation from synthetic microdata — not official statistics."
)
DISCLAIMER_FULL = (
    "All population weights are illustrative census-style parameters (not official "
    "Census/MoSPI/PLFS/SECC statistics). All beneficiary, exclusion, fiscal cost, "
    "and leakage figures are simulated estimates generated from synthetic adults "
    "with zero personal data. Prior art: BharatSim (Ashoka University + Thoughtworks)."
)

# All 28 States + 8 Union Territories (36 jurisdictions)
# (tx, ty) lay out an accurate, collision-free 9x9 India cartogram tile map.
# All numeric parameters are ILLUSTRATIVE census-style weights — NOT official data.
STATES: List[Dict[str, Any]] = [
    {"code": "UP", "name": "Uttar Pradesh", "type": "state", "region": "North", "popM": 237.0, "adultShare": 0.62, "ruralShare": 0.77, "agriShare": 0.56, "medianIncome": 11200, "femaleShare": 0.482, "elderlyShare": 0.088, "studentRate": 0.23, "digitalIdGap": 0.125, "leakageRisk": 1.18, "tx": 3, "ty": 3},
    {"code": "MH", "name": "Maharashtra", "type": "state", "region": "West", "popM": 126.0, "adultShare": 0.71, "ruralShare": 0.54, "agriShare": 0.44, "medianIncome": 18600, "femaleShare": 0.486, "elderlyShare": 0.118, "studentRate": 0.28, "digitalIdGap": 0.072, "leakageRisk": 0.88, "tx": 1, "ty": 5},
    {"code": "BR", "name": "Bihar", "type": "state", "region": "East", "popM": 128.0, "adultShare": 0.58, "ruralShare": 0.88, "agriShare": 0.61, "medianIncome": 8900, "femaleShare": 0.483, "elderlyShare": 0.082, "studentRate": 0.19, "digitalIdGap": 0.150, "leakageRisk": 1.28, "tx": 4, "ty": 3},
    {"code": "WB", "name": "West Bengal", "type": "state", "region": "East", "popM": 99.0, "adultShare": 0.71, "ruralShare": 0.67, "agriShare": 0.43, "medianIncome": 13400, "femaleShare": 0.491, "elderlyShare": 0.115, "studentRate": 0.24, "digitalIdGap": 0.095, "leakageRisk": 1.04, "tx": 4, "ty": 4},
    {"code": "MP", "name": "Madhya Pradesh", "type": "state", "region": "Central", "popM": 87.0, "adultShare": 0.65, "ruralShare": 0.72, "agriShare": 0.58, "medianIncome": 11600, "femaleShare": 0.485, "elderlyShare": 0.094, "studentRate": 0.22, "digitalIdGap": 0.118, "leakageRisk": 1.12, "tx": 1, "ty": 4},
    {"code": "TN", "name": "Tamil Nadu", "type": "state", "region": "South", "popM": 77.0, "adultShare": 0.75, "ruralShare": 0.51, "agriShare": 0.34, "medianIncome": 19200, "femaleShare": 0.502, "elderlyShare": 0.138, "studentRate": 0.34, "digitalIdGap": 0.052, "leakageRisk": 0.74, "tx": 3, "ty": 7},
    {"code": "RJ", "name": "Rajasthan", "type": "state", "region": "North", "popM": 81.0, "adultShare": 0.64, "ruralShare": 0.75, "agriShare": 0.57, "medianIncome": 12900, "femaleShare": 0.486, "elderlyShare": 0.095, "studentRate": 0.25, "digitalIdGap": 0.106, "leakageRisk": 1.06, "tx": 0, "ty": 4},
    {"code": "KA", "name": "Karnataka", "type": "state", "region": "South", "popM": 68.0, "adultShare": 0.73, "ruralShare": 0.60, "agriShare": 0.42, "medianIncome": 19500, "femaleShare": 0.496, "elderlyShare": 0.120, "studentRate": 0.31, "digitalIdGap": 0.064, "leakageRisk": 0.80, "tx": 2, "ty": 6},
    {"code": "GJ", "name": "Gujarat", "type": "state", "region": "West", "popM": 71.0, "adultShare": 0.70, "ruralShare": 0.56, "agriShare": 0.42, "medianIncome": 18200, "femaleShare": 0.483, "elderlyShare": 0.105, "studentRate": 0.26, "digitalIdGap": 0.068, "leakageRisk": 0.82, "tx": 0, "ty": 5},
    {"code": "AP", "name": "Andhra Pradesh", "type": "state", "region": "South", "popM": 53.0, "adultShare": 0.74, "ruralShare": 0.69, "agriShare": 0.48, "medianIncome": 16400, "femaleShare": 0.502, "elderlyShare": 0.125, "studentRate": 0.30, "digitalIdGap": 0.066, "leakageRisk": 0.84, "tx": 3, "ty": 6},
    {"code": "OD", "name": "Odisha", "type": "state", "region": "East", "popM": 46.0, "adultShare": 0.69, "ruralShare": 0.82, "agriShare": 0.54, "medianIncome": 11200, "femaleShare": 0.496, "elderlyShare": 0.114, "studentRate": 0.22, "digitalIdGap": 0.122, "leakageRisk": 1.02, "tx": 3, "ty": 5},
    {"code": "TG", "name": "Telangana", "type": "state", "region": "South", "popM": 38.0, "adultShare": 0.73, "ruralShare": 0.60, "agriShare": 0.45, "medianIncome": 18800, "femaleShare": 0.498, "elderlyShare": 0.112, "studentRate": 0.31, "digitalIdGap": 0.062, "leakageRisk": 0.80, "tx": 2, "ty": 5},
    {"code": "KL", "name": "Kerala", "type": "state", "region": "South", "popM": 35.5, "adultShare": 0.77, "ruralShare": 0.52, "agriShare": 0.21, "medianIncome": 21200, "femaleShare": 0.522, "elderlyShare": 0.165, "studentRate": 0.36, "digitalIdGap": 0.038, "leakageRisk": 0.68, "tx": 2, "ty": 7},
    {"code": "JH", "name": "Jharkhand", "type": "state", "region": "East", "popM": 40.0, "adultShare": 0.62, "ruralShare": 0.75, "agriShare": 0.56, "medianIncome": 10200, "femaleShare": 0.489, "elderlyShare": 0.088, "studentRate": 0.20, "digitalIdGap": 0.142, "leakageRisk": 1.22, "tx": 3, "ty": 4},
    {"code": "AS", "name": "Assam", "type": "state", "region": "Northeast", "popM": 36.0, "adultShare": 0.65, "ruralShare": 0.85, "agriShare": 0.52, "medianIncome": 11400, "femaleShare": 0.491, "elderlyShare": 0.086, "studentRate": 0.22, "digitalIdGap": 0.132, "leakageRisk": 1.15, "tx": 6, "ty": 4},
    {"code": "PB", "name": "Punjab", "type": "state", "region": "North", "popM": 30.8, "adultShare": 0.73, "ruralShare": 0.62, "agriShare": 0.36, "medianIncome": 18900, "femaleShare": 0.478, "elderlyShare": 0.128, "studentRate": 0.29, "digitalIdGap": 0.058, "leakageRisk": 0.85, "tx": 1, "ty": 2},
    {"code": "CG", "name": "Chhattisgarh", "type": "state", "region": "Central", "popM": 30.5, "adultShare": 0.65, "ruralShare": 0.76, "agriShare": 0.59, "medianIncome": 10900, "femaleShare": 0.498, "elderlyShare": 0.095, "studentRate": 0.21, "digitalIdGap": 0.128, "leakageRisk": 1.08, "tx": 2, "ty": 4},
    {"code": "HR", "name": "Haryana", "type": "state", "region": "North", "popM": 30.2, "adultShare": 0.69, "ruralShare": 0.63, "agriShare": 0.40, "medianIncome": 20600, "femaleShare": 0.472, "elderlyShare": 0.104, "studentRate": 0.29, "digitalIdGap": 0.060, "leakageRisk": 0.86, "tx": 1, "ty": 3},
    {"code": "DL", "name": "Delhi", "type": "ut", "region": "North", "popM": 21.5, "adultShare": 0.74, "ruralShare": 0.03, "agriShare": 0.02, "medianIncome": 28400, "femaleShare": 0.468, "elderlyShare": 0.098, "studentRate": 0.34, "digitalIdGap": 0.048, "leakageRisk": 0.78, "tx": 2, "ty": 3},
    {"code": "JK", "name": "Jammu & Kashmir", "type": "ut", "region": "North", "popM": 13.7, "adultShare": 0.68, "ruralShare": 0.72, "agriShare": 0.44, "medianIncome": 14600, "femaleShare": 0.478, "elderlyShare": 0.096, "studentRate": 0.27, "digitalIdGap": 0.098, "leakageRisk": 1.04, "tx": 1, "ty": 1},
    {"code": "UK", "name": "Uttarakhand", "type": "state", "region": "North", "popM": 11.7, "adultShare": 0.70, "ruralShare": 0.69, "agriShare": 0.48, "medianIncome": 16800, "femaleShare": 0.494, "elderlyShare": 0.114, "studentRate": 0.31, "digitalIdGap": 0.088, "leakageRisk": 0.90, "tx": 3, "ty": 2},
    {"code": "HP", "name": "Himachal Pradesh", "type": "state", "region": "North", "popM": 7.5, "adultShare": 0.74, "ruralShare": 0.89, "agriShare": 0.56, "medianIncome": 17600, "femaleShare": 0.498, "elderlyShare": 0.132, "studentRate": 0.33, "digitalIdGap": 0.062, "leakageRisk": 0.76, "tx": 2, "ty": 1},
    {"code": "TR", "name": "Tripura", "type": "state", "region": "Northeast", "popM": 4.2, "adultShare": 0.70, "ruralShare": 0.73, "agriShare": 0.45, "medianIncome": 12400, "femaleShare": 0.492, "elderlyShare": 0.104, "studentRate": 0.24, "digitalIdGap": 0.102, "leakageRisk": 0.94, "tx": 6, "ty": 6},
    {"code": "ML", "name": "Meghalaya", "type": "state", "region": "Northeast", "popM": 3.4, "adultShare": 0.58, "ruralShare": 0.79, "agriShare": 0.55, "medianIncome": 11800, "femaleShare": 0.498, "elderlyShare": 0.072, "studentRate": 0.22, "digitalIdGap": 0.138, "leakageRisk": 1.12, "tx": 6, "ty": 5},
    {"code": "MN", "name": "Manipur", "type": "state", "region": "Northeast", "popM": 3.2, "adultShare": 0.66, "ruralShare": 0.70, "agriShare": 0.47, "medianIncome": 12100, "femaleShare": 0.498, "elderlyShare": 0.092, "studentRate": 0.28, "digitalIdGap": 0.125, "leakageRisk": 1.14, "tx": 7, "ty": 5},
    {"code": "NL", "name": "Nagaland", "type": "state", "region": "Northeast", "popM": 2.2, "adultShare": 0.64, "ruralShare": 0.70, "agriShare": 0.52, "medianIncome": 13100, "femaleShare": 0.486, "elderlyShare": 0.082, "studentRate": 0.25, "digitalIdGap": 0.135, "leakageRisk": 1.18, "tx": 7, "ty": 4},
    {"code": "GA", "name": "Goa", "type": "state", "region": "West", "popM": 1.6, "adultShare": 0.77, "ruralShare": 0.37, "agriShare": 0.14, "medianIncome": 27800, "femaleShare": 0.496, "elderlyShare": 0.140, "studentRate": 0.35, "digitalIdGap": 0.036, "leakageRisk": 0.66, "tx": 1, "ty": 6},
    {"code": "AR", "name": "Arunachal Pradesh", "type": "state", "region": "Northeast", "popM": 1.6, "adultShare": 0.63, "ruralShare": 0.76, "agriShare": 0.54, "medianIncome": 13400, "femaleShare": 0.486, "elderlyShare": 0.074, "studentRate": 0.24, "digitalIdGap": 0.148, "leakageRisk": 1.20, "tx": 7, "ty": 3},
    {"code": "PY", "name": "Puducherry", "type": "ut", "region": "South", "popM": 1.6, "adultShare": 0.75, "ruralShare": 0.31, "agriShare": 0.15, "medianIncome": 21400, "femaleShare": 0.512, "elderlyShare": 0.126, "studentRate": 0.35, "digitalIdGap": 0.044, "leakageRisk": 0.72, "tx": 4, "ty": 7},
    {"code": "MZ", "name": "Mizoram", "type": "state", "region": "Northeast", "popM": 1.2, "adultShare": 0.66, "ruralShare": 0.48, "agriShare": 0.46, "medianIncome": 15400, "femaleShare": 0.496, "elderlyShare": 0.090, "studentRate": 0.27, "digitalIdGap": 0.096, "leakageRisk": 0.90, "tx": 7, "ty": 6},
    {"code": "CH", "name": "Chandigarh", "type": "ut", "region": "North", "popM": 1.2, "adultShare": 0.74, "ruralShare": 0.03, "agriShare": 0.02, "medianIncome": 29600, "femaleShare": 0.456, "elderlyShare": 0.102, "studentRate": 0.35, "digitalIdGap": 0.034, "leakageRisk": 0.68, "tx": 2, "ty": 2},
    {"code": "SK", "name": "Sikkim", "type": "state", "region": "Northeast", "popM": 0.7, "adultShare": 0.72, "ruralShare": 0.74, "agriShare": 0.42, "medianIncome": 21800, "femaleShare": 0.476, "elderlyShare": 0.102, "studentRate": 0.32, "digitalIdGap": 0.064, "leakageRisk": 0.76, "tx": 5, "ty": 3},
    {"code": "DN", "name": "DNH & Daman and Diu", "type": "ut", "region": "West", "popM": 0.6, "adultShare": 0.70, "ruralShare": 0.51, "agriShare": 0.22, "medianIncome": 19800, "femaleShare": 0.415, "elderlyShare": 0.068, "studentRate": 0.24, "digitalIdGap": 0.066, "leakageRisk": 0.80, "tx": 0, "ty": 6},
    {"code": "AN", "name": "Andaman & Nicobar", "type": "ut", "region": "Islands", "popM": 0.4, "adultShare": 0.74, "ruralShare": 0.62, "agriShare": 0.26, "medianIncome": 20800, "femaleShare": 0.472, "elderlyShare": 0.104, "studentRate": 0.27, "digitalIdGap": 0.092, "leakageRisk": 0.86, "tx": 8, "ty": 8},
    {"code": "LA", "name": "Ladakh", "type": "ut", "region": "North", "popM": 0.3, "adultShare": 0.70, "ruralShare": 0.77, "agriShare": 0.48, "medianIncome": 15800, "femaleShare": 0.464, "elderlyShare": 0.102, "studentRate": 0.26, "digitalIdGap": 0.120, "leakageRisk": 0.96, "tx": 2, "ty": 0},
    {"code": "LD", "name": "Lakshadweep", "type": "ut", "region": "Islands", "popM": 0.07, "adultShare": 0.73, "ruralShare": 0.22, "agriShare": 0.16, "medianIncome": 21600, "femaleShare": 0.490, "elderlyShare": 0.118, "studentRate": 0.30, "digitalIdGap": 0.058, "leakageRisk": 0.74, "tx": 0, "ty": 8},
]

STATE_INDEX: Dict[str, int] = {s["code"]: i for i, s in enumerate(STATES)}

GROUPS: Dict[str, str] = {
    "women_farmers": "Women Farmers",
    "farmers": "Farmers",
    "students": "Students (18+)",
    "elderly": "Elderly (60+)",
    "women": "Women",
    "all_adults": "All Adults",
}

PRESETS: Dict[str, Dict[str, Any]] = {
    "women_farmers_dbt": {
        "name": "Women Farmers DBT",
        "group": "women_farmers",
        "amount": 2000,
        "income_cap": 25000,
        "residence": "rural",
        "min_age": 18,
        "max_age": 85,
        "leakage": 10.0,
        "admin": 3.0,
        "barrier": 1.0,
        "excl_doc": 5.0,
        "excl_auth": 3.5,
        "excl_bank": 3.5,
        "excl_dist": 2.6,
        "note": "Illustrative rural women cultivator monthly cash transfer archetype.",
    },
    "universal_farmers": {
        "name": "Universal Farmers Support",
        "group": "farmers",
        "amount": 500,
        "income_cap": 0,
        "residence": "all",
        "min_age": 18,
        "max_age": 85,
        "leakage": 12.0,
        "admin": 3.5,
        "barrier": 1.0,
        "excl_doc": 5.0,
        "excl_auth": 3.5,
        "excl_bank": 3.5,
        "excl_dist": 2.6,
        "note": "Illustrative flat income support archetype (no income ceiling).",
    },
    "old_age_pension": {
        "name": "Old-Age Social Pension",
        "group": "elderly",
        "amount": 1500,
        "income_cap": 15000,
        "residence": "all",
        "min_age": 60,
        "max_age": 85,
        "leakage": 9.0,
        "admin": 2.5,
        "barrier": 1.0,
        "excl_doc": 5.0,
        "excl_auth": 3.5,
        "excl_bank": 3.5,
        "excl_dist": 2.6,
        "note": "Illustrative targeted senior-citizen pension archetype.",
    },
    "youth_stipend": {
        "name": "Youth Student Stipend",
        "group": "students",
        "amount": 1000,
        "income_cap": 30000,
        "residence": "all",
        "min_age": 18,
        "max_age": 25,
        "leakage": 8.0,
        "admin": 4.0,
        "barrier": 1.0,
        "excl_doc": 5.0,
        "excl_auth": 3.5,
        "excl_bank": 3.5,
        "excl_dist": 2.6,
        "note": "Illustrative higher-ed / skilling youth stipend archetype.",
    },
    "women_basic": {
        "name": "Women Basic Transfer",
        "group": "women",
        "amount": 1500,
        "income_cap": 20000,
        "residence": "all",
        "min_age": 18,
        "max_age": 85,
        "leakage": 10.0,
        "admin": 3.0,
        "barrier": 1.0,
        "excl_doc": 5.0,
        "excl_auth": 3.5,
        "excl_bank": 3.5,
        "excl_dist": 2.6,
        "note": "Illustrative means-tested women's monthly transfer archetype.",
    },
    "targeted_ubi": {
        "name": "Targeted Adult Floor",
        "group": "all_adults",
        "amount": 1000,
        "income_cap": 12000,
        "residence": "all",
        "min_age": 18,
        "max_age": 85,
        "leakage": 11.0,
        "admin": 3.5,
        "barrier": 1.0,
        "excl_doc": 5.0,
        "excl_auth": 3.5,
        "excl_bank": 3.5,
        "excl_dist": 2.6,
        "note": "Illustrative low-income adult guaranteed floor archetype.",
    },
}

# Mutually exclusive exclusion-by-cause definitions (4 equal fixed lanes derived
# from each agent's latent barrier_u so each lever moves ONLY its own cause and
# cause counts sum exactly to total excluded with zero double-counting).
# Per-cause baseline rates (%) are scaled by state/rural/income risk relative to
# EXCLUSION_RISK_REF (0.15) and by the global barrier multiplier.
EXCLUSION_RISK_REF = 0.15
EXCLUSION_MAX_CAUSE_PCT = 25.0
EXCLUSION_CAUSES: List[Dict[str, Any]] = [
    {"key": "doc", "field": "excl_doc", "label": "Missing document", "short": "Missing doc", "default": 5.0, "color": "#b91c1c"},
    {"key": "auth", "field": "excl_auth", "label": "Failed authentication", "short": "Failed auth", "default": 3.5, "color": "#d97706"},
    {"key": "bank", "field": "excl_bank", "label": "Dormant / unbanked account", "short": "Dormant / unbanked", "default": 3.5, "color": "#4338ca"},
    {"key": "dist", "field": "excl_dist", "label": "Distance / awareness", "short": "Distance / aware.", "default": 2.6, "color": "#0f766e"},
]


def clamp(v: float, lo: float, hi: float) -> float:
    """Clamp to [lo, hi]; non-finite input (NaN/inf) falls back to lo."""
    v = float(v)
    if not math.isfinite(v):
        return lo
    return lo if v < lo else (hi if v > hi else v)


def _imul32(a: int, b: int) -> int:
    return ((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF)) & 0xFFFFFFFF


def make_rng(seed: int):
    """Exact 32-bit parity with JavaScript mulberry32(seed)."""
    state = [seed & 0xFFFFFFFF]

    def rng() -> float:
        a = (state[0] + 0x6D2B79F5) & 0xFFFFFFFF
        state[0] = a
        t = _imul32(a ^ (a >> 15), 1 | a)
        t = ((t + _imul32(t ^ (t >> 7), 61 | t)) ^ t) & 0xFFFFFFFF
        t = (t ^ (t >> 14)) & 0xFFFFFFFF
        return t / 4294967296.0

    return rng


def allocate_counts(total_n: int, min_per_state: int = MIN_AGENTS_PER_STATE) -> List[int]:
    n_states = len(STATES)
    if min_per_state * n_states > total_n:
        min_per_state = max(1, total_n // n_states)
    remaining = total_n - min_per_state * n_states
    total_adult = sum(s["popM"] * s["adultShare"] for s in STATES)
    raw = [(s["popM"] * s["adultShare"] / total_adult) * remaining for s in STATES]
    counts = [min_per_state + int(math.floor(x)) for x in raw]
    leftover = total_n - sum(counts)
    order = sorted(range(n_states), key=lambda i: (-(raw[i] - math.floor(raw[i])), i))
    for k in range(leftover):
        counts[order[k]] += 1
    return counts


def generate_population(seed: int = DEFAULT_SEED, n_agents: int = DEFAULT_AGENTS) -> Dict[str, Any]:
    """
    Generate a seeded, stratified, weighted synthetic adult (18-85) cohort.
    Matches the JavaScript engine in index.html identically.
    """
    rng = make_rng(seed)
    counts = allocate_counts(n_agents, MIN_AGENTS_PER_STATE)

    state_idx: List[int] = []
    weights: List[float] = []
    rural: List[int] = []
    female: List[int] = []
    age: List[int] = []
    farmer: List[int] = []
    student: List[int] = []
    income: List[int] = []
    barrier_u: List[float] = []

    total_pop_m = 0.0
    total_adult_m = 0.0

    for si, s in enumerate(STATES):
        n_s = counts[si]
        adult_m = s["popM"] * s["adultShare"]
        total_pop_m += s["popM"]
        total_adult_m += adult_m
        w = (adult_m * 1_000_000.0) / n_s

        for _ in range(n_s):
            u_rural = rng()
            is_rural = 1 if u_rural < s["ruralShare"] else 0

            u_female = rng()
            is_female = 1 if u_female < s["femaleShare"] else 0

            u_age1 = rng()
            u_age2 = rng()
            if u_age1 < s["elderlyShare"]:
                a_val = 60 + int(math.floor(u_age2 * 26))
            elif u_age1 < s["elderlyShare"] + 0.24:
                a_val = 18 + int(math.floor(u_age2 * 8))
            else:
                a_val = 26 + int(math.floor(u_age2 * 34))

            u_farm = rng()
            farm_prob = clamp(s["agriShare"] * (0.72 if is_rural else 0.08), 0.01, 0.75)
            is_farmer = 1 if u_farm < farm_prob else 0

            u_stud = rng()
            if 18 <= a_val <= 25:
                stud_prob = clamp(s["studentRate"] * (0.78 if is_rural else 1.28), 0.05, 0.72)
            elif 26 <= a_val <= 29:
                stud_prob = 0.025
            else:
                stud_prob = 0.0
            is_student = 1 if u_stud < stud_prob else 0

            u1 = rng()
            if u1 < 1e-12:
                u1 = 1e-12
            u2 = rng()
            z = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
            med = s["medianIncome"] * (0.74 if is_rural else 1.34) * (0.86 if is_farmer else 1.0)
            raw_inc = med * math.exp(0.68 * z)
            inc = int(round(clamp(raw_inc, 1200.0, 400000.0)))

            b_u = rng()

            state_idx.append(si)
            weights.append(w)
            rural.append(is_rural)
            female.append(is_female)
            age.append(a_val)
            farmer.append(is_farmer)
            student.append(is_student)
            income.append(inc)
            barrier_u.append(b_u)

    # Compute weighted national income quintile cutoffs deterministically
    order = sorted(range(n_agents), key=lambda i: (income[i], i))
    total_weight = sum(weights)
    cum = 0.0
    targets = [0.20 * total_weight, 0.40 * total_weight, 0.60 * total_weight, 0.80 * total_weight]
    cutoffs = [0, 0, 0, 0]
    t_idx = 0
    for idx in order:
        cum += weights[idx]
        while t_idx < 4 and cum >= targets[t_idx]:
            cutoffs[t_idx] = income[idx]
            t_idx += 1
    while t_idx < 4:
        cutoffs[t_idx] = income[order[-1]]
        t_idx += 1

    quintile = [
        0 if inc <= cutoffs[0] else (
            1 if inc <= cutoffs[1] else (
                2 if inc <= cutoffs[2] else (
                    3 if inc <= cutoffs[3] else 4
                )
            )
        )
        for inc in income
    ]

    # Weighted mean leakage risk for transparency
    total_adult_weighted = sum(s["popM"] * s["adultShare"] for s in STATES)
    mean_leak_risk = sum(s["popM"] * s["adultShare"] * s["leakageRisk"] for s in STATES) / total_adult_weighted

    return {
        "seed": seed,
        "n_agents": n_agents,
        "counts": counts,
        "state_idx": state_idx,
        "weights": weights,
        "rural": rural,
        "female": female,
        "age": age,
        "farmer": farmer,
        "student": student,
        "income": income,
        "barrier_u": barrier_u,
        "quintile": quintile,
        "quintile_cutoffs": cutoffs,
        "total_pop_m": total_pop_m,
        "total_adult_m": total_adult_m,
        "total_weight": total_weight,
        "mean_leakage_risk": mean_leak_risk,
    }


def normalize_scheme(raw: Dict[str, Any]) -> Dict[str, Any]:
    group = raw.get("group", "women_farmers")
    if group not in GROUPS:
        raise ValueError(f"Unknown target group '{group}'. Choose from: {', '.join(GROUPS)}")
    residence = raw.get("residence", "all")
    if residence not in ("all", "rural", "urban"):
        raise ValueError("residence must be 'all', 'rural', or 'urban'")
    min_age = int(clamp(int(raw.get("min_age", 18)), 18, 85))
    max_age = int(clamp(int(raw.get("max_age", 85)), 18, 85))
    if min_age > max_age:
        min_age, max_age = max_age, min_age
    return {
        "name": str(raw.get("name") or GROUPS[group]),
        "group": group,
        "amount": float(clamp(float(raw.get("amount", 2000)), 0.0, 50000.0)),
        "income_cap": int(max(0, int(raw.get("income_cap", 25000)))),
        "residence": residence,
        "min_age": min_age,
        "max_age": max_age,
        "leakage": float(clamp(float(raw.get("leakage", 10.0)), 0.0, 50.0)),
        "admin": float(clamp(float(raw.get("admin", 3.0)), 0.0, 25.0)),
        "barrier": float(clamp(float(raw.get("barrier", 1.0)), 0.0, 2.5)),
        "excl_doc": float(clamp(float(5.0 if raw.get("excl_doc") is None else raw.get("excl_doc")), 0.0, EXCLUSION_MAX_CAUSE_PCT)),
        "excl_auth": float(clamp(float(3.5 if raw.get("excl_auth") is None else raw.get("excl_auth")), 0.0, EXCLUSION_MAX_CAUSE_PCT)),
        "excl_bank": float(clamp(float(3.5 if raw.get("excl_bank") is None else raw.get("excl_bank")), 0.0, EXCLUSION_MAX_CAUSE_PCT)),
        "excl_dist": float(clamp(float(2.6 if raw.get("excl_dist") is None else raw.get("excl_dist")), 0.0, EXCLUSION_MAX_CAUSE_PCT)),
    }


def _agent_matches_group(group: str, is_female: int, is_farmer: int, is_student: int, a_val: int) -> bool:
    if group == "women_farmers":
        return bool(is_female and is_farmer)
    if group == "farmers":
        return bool(is_farmer)
    if group == "students":
        return bool(is_student)
    if group == "elderly":
        return a_val >= 60
    if group == "women":
        return bool(is_female)
    return True  # all_adults


def evaluate_scheme(
    pop: Dict[str, Any],
    scheme_raw: Dict[str, Any],
    state_filter: str = "ALL",
    include_flags: bool = False,
) -> Dict[str, Any]:
    """
    Evaluate a welfare scheme on the synthetic population.
    Fiscal accounting (per beneficiary, annual = x12):
      direct_benefit = beneficiaries * amount * 12
      leakage        = direct_benefit * clamp((leakage_pct/100) * state.leakageRisk, 0, 0.60)
      admin          = (direct_benefit + leakage) * (admin_pct / 100)
      gross_cost     = direct_benefit + leakage + admin
    """
    scheme = normalize_scheme(scheme_raw)
    sf = (state_filter or "ALL").upper()
    filter_idx = -1 if sf == "ALL" else STATE_INDEX.get(sf, -2)
    if filter_idx == -2:
        raise ValueError(f"Unknown state/UT code '{state_filter}'. Use --list-states.")

    group = scheme["group"]
    amount_yr = scheme["amount"] * 12.0
    cap = scheme["income_cap"]
    res = scheme["residence"]
    min_age = scheme["min_age"]
    max_age = scheme["max_age"]
    leak_base = scheme["leakage"] / 100.0
    admin_rate = scheme["admin"] / 100.0
    barrier_mult = scheme["barrier"]
    cause_rates = [
        scheme["excl_doc"] / 100.0,
        scheme["excl_auth"] / 100.0,
        scheme["excl_bank"] / 100.0,
        scheme["excl_dist"] / 100.0,
    ]
    n_causes = len(EXCLUSION_CAUSES)

    n_states = len(STATES)
    st_sample = [0] * n_states
    st_scope = [0.0] * n_states
    st_elig = [0.0] * n_states
    st_ben = [0.0] * n_states
    st_excl = [0.0] * n_states
    st_excl_c = [[0.0] * n_causes for _ in range(n_states)]
    st_direct = [0.0] * n_states  # rupees
    st_leak = [0.0] * n_states    # rupees
    st_admin = [0.0] * n_states   # rupees

    q_ben = [0.0] * 5
    q_elig = [0.0] * 5
    q_direct = [0.0] * 5
    total_excl_c = [0.0] * n_causes

    state_eff_leak = [clamp(leak_base * s["leakageRisk"], 0.0, 0.60) for s in STATES]

    s_idx_arr = pop["state_idx"]
    w_arr = pop["weights"]
    rural_arr = pop["rural"]
    female_arr = pop["female"]
    age_arr = pop["age"]
    farmer_arr = pop["farmer"]
    student_arr = pop["student"]
    inc_arr = pop["income"]
    b_arr = pop["barrier_u"]
    q_arr = pop["quintile"]

    total_scope = 0.0
    total_elig = 0.0
    total_ben = 0.0
    total_excl = 0.0
    total_direct = 0.0
    total_leak = 0.0
    total_admin = 0.0
    scope_sample = 0

    ben_flags = bytearray(pop["n_agents"]) if include_flags else None
    scope_flags = bytearray(pop["n_agents"]) if include_flags else None

    for i in range(pop["n_agents"]):
        si = s_idx_arr[i]
        if filter_idx != -1 and si != filter_idx:
            continue
        w = w_arr[i]
        scope_sample += 1
        st_sample[si] += 1
        st_scope[si] += w
        total_scope += w
        if scope_flags is not None:
            scope_flags[i] = 1

        is_rural = rural_arr[i]
        if res == "rural" and not is_rural:
            continue
        if res == "urban" and is_rural:
            continue
        a_val = age_arr[i]
        if a_val < min_age or a_val > max_age:
            continue
        if not _agent_matches_group(group, female_arr[i], farmer_arr[i], student_arr[i], a_val):
            continue
        if cap > 0 and inc_arr[i] > cap:
            continue

        qi = q_arr[i]
        st_elig[si] += w
        q_elig[qi] += w
        total_elig += w

        s = STATES[si]
        risk_scale = (
            s["digitalIdGap"]
            * (1.25 if is_rural else 0.72)
            * (1.20 if qi <= 1 else 0.85)
            / EXCLUSION_RISK_REF
        ) * barrier_mult
        bu = b_arr[i]
        lane = int(math.floor(bu * 4.0))
        if lane > 3:
            lane = 3
        lane_u = bu * 4.0 - lane
        p_cause = clamp(cause_rates[lane] * risk_scale, 0.0, 0.25)
        if lane_u < 4.0 * p_cause:
            st_excl[si] += w
            st_excl_c[si][lane] += w
            total_excl += w
            total_excl_c[lane] += w
        else:
            st_ben[si] += w
            q_ben[qi] += w
            total_ben += w
            d = w * amount_yr
            lk = d * state_eff_leak[si]
            ad = (d + lk) * admin_rate
            st_direct[si] += d
            st_leak[si] += lk
            st_admin[si] += ad
            q_direct[qi] += d
            total_direct += d
            total_leak += lk
            total_admin += ad
            if ben_flags is not None:
                ben_flags[i] = 1

    total_gross = total_direct + total_leak + total_admin
    cr = 1e7  # 1 Crore rupees

    per_state: List[Dict[str, Any]] = []
    for si, s in enumerate(STATES):
        if filter_idx != -1 and si != filter_idx:
            continue
        gross_s = st_direct[si] + st_leak[si] + st_admin[si]
        excl_s = st_excl[si]
        elig_s = st_elig[si]
        sc_causes = st_excl_c[si]
        per_state.append({
            "code": s["code"],
            "name": s["name"],
            "type": s["type"],
            "region": s["region"],
            "sample_n": st_sample[si],
            "illustrative_pop_m": s["popM"],
            "adult_scope": st_scope[si],
            "eligible": elig_s,
            "beneficiaries": st_ben[si],
            "excluded": excl_s,
            "excl_doc": sc_causes[0],
            "excl_auth": sc_causes[1],
            "excl_bank": sc_causes[2],
            "excl_dist": sc_causes[3],
            "excl_doc_pct_excl": (sc_causes[0] / excl_s * 100.0) if excl_s > 0 else 0.0,
            "excl_auth_pct_excl": (sc_causes[1] / excl_s * 100.0) if excl_s > 0 else 0.0,
            "excl_bank_pct_excl": (sc_causes[2] / excl_s * 100.0) if excl_s > 0 else 0.0,
            "excl_dist_pct_excl": (sc_causes[3] / excl_s * 100.0) if excl_s > 0 else 0.0,
            "excl_doc_pct_elig": (sc_causes[0] / elig_s * 100.0) if elig_s > 0 else 0.0,
            "excl_auth_pct_elig": (sc_causes[1] / elig_s * 100.0) if elig_s > 0 else 0.0,
            "excl_bank_pct_elig": (sc_causes[2] / elig_s * 100.0) if elig_s > 0 else 0.0,
            "excl_dist_pct_elig": (sc_causes[3] / elig_s * 100.0) if elig_s > 0 else 0.0,
            "coverage_pct": (st_ben[si] / st_scope[si] * 100.0) if st_scope[si] > 0 else 0.0,
            "exclusion_rate_pct": (excl_s / elig_s * 100.0) if elig_s > 0 else 0.0,
            "direct_cr": st_direct[si] / cr,
            "leakage_cr": st_leak[si] / cr,
            "admin_cr": st_admin[si] / cr,
            "gross_cr": gross_s / cr,
            "eff_leakage_pct": state_eff_leak[si] * 100.0,
            "leakage_share_of_gross_pct": (st_leak[si] / gross_s * 100.0) if gross_s > 0 else 0.0,
        })

    bottom40_direct = q_direct[0] + q_direct[1]
    bottom40_share_pct = (bottom40_direct / total_direct * 100.0) if total_direct > 0 else 0.0
    top20_share_pct = (q_direct[4] / total_direct * 100.0) if total_direct > 0 else 0.0
    delivery_eff_pct = (total_direct / total_gross * 100.0) if total_gross > 0 else 0.0
    eff_leak_of_direct_pct = (total_leak / total_direct * 100.0) if total_direct > 0 else 0.0
    excl_rate_pct = (total_excl / total_elig * 100.0) if total_elig > 0 else 0.0
    cov_pct = (total_ben / total_scope * 100.0) if total_scope > 0 else 0.0
    cost_per_ben_yr = (total_gross / total_ben) if total_ben > 0 else 0.0

    exclusion_causes: List[Dict[str, Any]] = [
        {
            "key": c["key"],
            "field": c["field"],
            "label": c["label"],
            "short": c["short"],
            "color": c["color"],
            "rate_pct": scheme[c["field"]],
            "count": total_excl_c[ci],
            "share_of_excluded_pct": (total_excl_c[ci] / total_excl * 100.0) if total_excl > 0 else 0.0,
            "share_of_eligible_pct": (total_excl_c[ci] / total_elig * 100.0) if total_elig > 0 else 0.0,
        }
        for ci, c in enumerate(EXCLUSION_CAUSES)
    ]
    top_cause = max(exclusion_causes, key=lambda r: r["count"]) if total_excl > 0 else None
    top_cause_note = (
        f", led by {top_cause['label']} ({format_indian_count(top_cause['count'])}, {top_cause['share_of_excluded_pct']:.1f}% of excluded)"
        if top_cause is not None
        else ""
    )

    # Diagnostics (deterministic rule-based policy insights)
    diagnostics: List[Dict[str, str]] = []
    if excl_rate_pct >= 12.0:
        diagnostics.append({
            "level": "warn",
            "title": "High exclusion risk (Type I error)",
            "text": f"Access/e-KYC barriers exclude {excl_rate_pct:.1f}% of eligible adults ({format_indian_count(total_excl)}){top_cause_note}. Halving friction would widen coverage substantially without changing eligibility rules.",
        })
    elif total_elig > 0:
        diagnostics.append({
            "level": "ok",
            "title": "Moderate exclusion friction",
            "text": f"Estimated exclusion error is {excl_rate_pct:.1f}% of eligible adults ({format_indian_count(total_excl)}){top_cause_note}. Targeted assisted enrolment can still capture last-mile households.",
        })
    if total_gross > 0 and eff_leak_of_direct_pct >= 9.0:
        extra_ben = (total_leak * 0.5) / (scheme["amount"] * 12.0) if scheme["amount"] > 0 else 0.0
        diagnostics.append({
            "level": "warn",
            "title": "Material leakage overhead",
            "text": f"Estimated leakage adds ₹{total_leak / cr:,.0f} Cr/yr ({eff_leak_of_direct_pct:.1f}% of direct transfers). Halving leakage frees ₹{(total_leak * 0.5) / cr:,.0f} Cr/yr (~{format_indian_count(extra_ben)} more beneficiaries).",
        })
    if total_direct > 0:
        if bottom40_share_pct >= 65.0:
            diagnostics.append({
                "level": "good",
                "title": "Strongly progressive targeting",
                "text": f"{bottom40_share_pct:.1f}% of direct benefits reach the poorest 40% (Q1–Q2); only {top20_share_pct:.1f}% reaches the richest quintile (Q5).",
            })
        elif bottom40_share_pct < 45.0:
            diagnostics.append({
                "level": "warn",
                "title": "Diluted progressivity / inclusion error",
                "text": f"Only {bottom40_share_pct:.1f}% of direct benefits reach the poorest 40% (Q1–Q2), while {top20_share_pct:.1f}% goes to Q5. Tightening the income cap sharpens equity.",
            })
        else:
            diagnostics.append({
                "level": "info",
                "title": "Balanced incidence across quintiles",
                "text": f"{bottom40_share_pct:.1f}% of direct benefits reach the poorest 40% (Q1–Q2) and {top20_share_pct:.1f}% reaches Q5.",
            })
    if len(per_state) > 1:
        worst_excl = max(per_state, key=lambda r: r["excluded"])
        if worst_excl["excluded"] > 0:
            diagnostics.append({
                "level": "info",
                "title": f"Largest unmet need: {worst_excl['name']}",
                "text": f"{worst_excl['name']} accounts for {format_indian_count(worst_excl['excluded'])} excluded eligible adults ({worst_excl['exclusion_rate_pct']:.1f}% of its eligible pool).",
            })

    out: Dict[str, Any] = {
        "scheme": scheme,
        "state_filter": sf,
        "seed": pop["seed"],
        "n_agents_total": pop["n_agents"],
        "sample_n": scope_sample,
        "totals": {
            "adult_scope": total_scope,
            "eligible": total_elig,
            "beneficiaries": total_ben,
            "excluded": total_excl,
            "excl_doc": total_excl_c[0],
            "excl_auth": total_excl_c[1],
            "excl_bank": total_excl_c[2],
            "excl_dist": total_excl_c[3],
            "coverage_pct": cov_pct,
            "exclusion_rate_pct": excl_rate_pct,
            "direct_cr": total_direct / cr,
            "leakage_cr": total_leak / cr,
            "admin_cr": total_admin / cr,
            "gross_cr": total_gross / cr,
            "monthly_gross_cr": (total_gross / 12.0) / cr,
            "leakage_rate_on_direct_pct": eff_leak_of_direct_pct,
            "leakage_share_of_gross_pct": (total_leak / total_gross * 100.0) if total_gross > 0 else 0.0,
            "admin_share_of_gross_pct": (total_admin / total_gross * 100.0) if total_gross > 0 else 0.0,
            "delivery_efficiency_pct": delivery_eff_pct,
            "cost_per_beneficiary_yr": cost_per_ben_yr,
            "bottom40_share_pct": bottom40_share_pct,
            "top20_share_pct": top20_share_pct,
        },
        "exclusion_causes": exclusion_causes,
        "quintiles": [
            {
                "label": ["Q1 Poorest", "Q2 Lower", "Q3 Middle", "Q4 Upper", "Q5 Richest"][qi],
                "eligible": q_elig[qi],
                "beneficiaries": q_ben[qi],
                "direct_cr": q_direct[qi] / cr,
                "share_of_direct_pct": (q_direct[qi] / total_direct * 100.0) if total_direct > 0 else 0.0,
            }
            for qi in range(5)
        ],
        "states": per_state,
        "diagnostics": diagnostics,
    }
    if include_flags:
        out["_ben_flags"] = ben_flags
        out["_scope_flags"] = scope_flags
    return out


def compare_schemes(
    pop: Dict[str, Any],
    scheme_a: Dict[str, Any],
    scheme_b: Dict[str, Any],
    state_filter: str = "ALL",
) -> Dict[str, Any]:
    res_a = evaluate_scheme(pop, scheme_a, state_filter, include_flags=True)
    res_b = evaluate_scheme(pop, scheme_b, state_filter, include_flags=True)

    fa = res_a.pop("_ben_flags")
    fb = res_b.pop("_ben_flags")
    sc = res_a.pop("_scope_flags")
    res_b.pop("_scope_flags")

    both = 0.0
    a_only = 0.0
    b_only = 0.0
    neither = 0.0
    w_arr = pop["weights"]
    for i in range(pop["n_agents"]):
        if not sc[i]:
            continue
        w = w_arr[i]
        in_a = fa[i]
        in_b = fb[i]
        if in_a and in_b:
            both += w
        elif in_a:
            a_only += w
        elif in_b:
            b_only += w
        else:
            neither += w

    ta = res_a["totals"]
    tb = res_b["totals"]

    deltas = {
        "beneficiaries": tb["beneficiaries"] - ta["beneficiaries"],
        "excluded": tb["excluded"] - ta["excluded"],
        "excl_doc": tb["excl_doc"] - ta["excl_doc"],
        "excl_auth": tb["excl_auth"] - ta["excl_auth"],
        "excl_bank": tb["excl_bank"] - ta["excl_bank"],
        "excl_dist": tb["excl_dist"] - ta["excl_dist"],
        "gross_cr": tb["gross_cr"] - ta["gross_cr"],
        "direct_cr": tb["direct_cr"] - ta["direct_cr"],
        "leakage_cr": tb["leakage_cr"] - ta["leakage_cr"],
        "admin_cr": tb["admin_cr"] - ta["admin_cr"],
        "coverage_pp": tb["coverage_pct"] - ta["coverage_pct"],
        "exclusion_rate_pp": tb["exclusion_rate_pct"] - ta["exclusion_rate_pct"],
        "bottom40_share_pp": tb["bottom40_share_pct"] - ta["bottom40_share_pct"],
        "delivery_efficiency_pp": tb["delivery_efficiency_pct"] - ta["delivery_efficiency_pct"],
    }

    per_state_delta = []
    for sa, sb in zip(res_a["states"], res_b["states"]):
        per_state_delta.append({
            "code": sa["code"],
            "name": sa["name"],
            "delta_beneficiaries": sb["beneficiaries"] - sa["beneficiaries"],
            "delta_excluded": sb["excluded"] - sa["excluded"],
            "delta_gross_cr": sb["gross_cr"] - sa["gross_cr"],
            "delta_coverage_pp": sb["coverage_pct"] - sa["coverage_pct"],
        })

    return {
        "a": res_a,
        "b": res_b,
        "deltas": deltas,
        "overlap": {
            "both": both,
            "a_only": a_only,
            "b_only": b_only,
            "neither": neither,
        },
        "per_state_delta": per_state_delta,
    }


def format_indian_count(val: float) -> str:
    if not math.isfinite(val):
        return "—"
    av = abs(val)
    sign = "-" if val < 0 else ""
    if av >= 1e7:
        return f"{sign}{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}{av / 1e5:.2f} L"
    if av >= 1e3:
        return f"{sign}{av / 1e3:.1f}K"
    return f"{sign}{av:.0f}"


def format_inr_cr(val: float) -> str:
    if not math.isfinite(val):
        return "—"
    sign = "-" if val < 0 else ""
    s = f"{abs(val):.0f}"
    if len(s) > 3:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        s = ",".join(reversed(groups)) + "," + last3
    return f"{sign}₹{s} Cr"


def format_scheme_summary(s: Dict[str, Any]) -> str:
    cap = "Universal (no cap)" if s["income_cap"] <= 0 else f"<= ₹{s['income_cap']:,}/mo"
    return (
        f"{GROUPS[s['group']]} | {s['residence'].capitalize()} | Age {s['min_age']}-{s['max_age']} | "
        f"₹{s['amount']:,.0f}/mo | Cap: {cap} | Leak: {s['leakage']:.1f}% | Admin: {s['admin']:.1f}% | "
        f"Excl(D/A/B/Di): {s['excl_doc']:.1f}/{s['excl_auth']:.1f}/{s['excl_bank']:.1f}/{s['excl_dist']:.1f}% | "
        f"Barrier: {s['barrier']:.1f}x"
    )


def render_text_single(res: Dict[str, Any], show_all_states: bool = False) -> str:
    t = res["totals"]
    s = res["scheme"]
    lines = [
        "=" * 78,
        f"{PROJECT_NAME} ({PROJECT_TAMIL}) — {TAGLINE}",
        f"DISCLAIMER: {DISCLAIMER_SHORT}",
        "=" * 78,
        f"Scheme    : {s['name']}",
        f"Parameters: {format_scheme_summary(s)}",
        f"Scope     : {res['state_filter']} | Seed: {res['seed']} | Sample: n={res['sample_n']:,} synthetic adults",
        "-" * 78,
        f"  Adult Scope (18+)         : {format_indian_count(t['adult_scope'])}",
        f"  Eligible Pool             : {format_indian_count(t['eligible'])}",
        f"  Beneficiaries Reached     : {format_indian_count(t['beneficiaries'])}  ({t['coverage_pct']:.2f}% of scope)",
        f"  Excluded Eligible (Type I): {format_indian_count(t['excluded'])}  ({t['exclusion_rate_pct']:.1f}% of eligible)",
        f"  Annual Gross Fiscal Cost  : {format_inr_cr(t['gross_cr'])}  ({format_inr_cr(t['monthly_gross_cr'])}/mo)",
        f"    -> Direct to Citizens   : {format_inr_cr(t['direct_cr'])}  ({t['delivery_efficiency_pct']:.1f}% efficiency)",
        f"    -> Est. Leakage         : {format_inr_cr(t['leakage_cr'])}  ({t['leakage_share_of_gross_pct']:.1f}% of gross)",
        f"    -> Admin Overhead       : {format_inr_cr(t['admin_cr'])}  ({t['admin_share_of_gross_pct']:.1f}% of gross)",
        f"  Bottom-40% Benefit Share  : {t['bottom40_share_pct']:.1f}%  |  Top-20% (Q5): {t['top20_share_pct']:.1f}%",
        "-" * 78,
        "Excluded Eligible by Cause (mutually exclusive — zero double-counting):",
        f"  {'Cause':<28} {'Excluded':>10} {'% of Excl':>10} {'% of Elig':>10}  {'Base':>6}",
    ]
    for c in res["exclusion_causes"]:
        bar = "#" * int(round(c["share_of_excluded_pct"] / 4.0))
        lines.append(
            f"  {c['label']:<28} {format_indian_count(c['count']):>10} "
            f"{c['share_of_excluded_pct']:9.1f}% {c['share_of_eligible_pct']:9.2f}%  "
            f"{c['rate_pct']:5.1f}%  {bar}"
        )
    lines.append(
        f"  {'Total Excluded':<28} {format_indian_count(t['excluded']):>10} "
        f"{(100.0 if t['excluded'] > 0 else 0.0):9.1f}% {t['exclusion_rate_pct']:9.2f}%  "
        f"{sum(c['rate_pct'] for c in res['exclusion_causes']):5.1f}%"
    )
    lines += [
        "-" * 78,
        "Income Quintile Incidence (direct transfers):",
    ]
    for q in res["quintiles"]:
        bar = "#" * int(round(q["share_of_direct_pct"] / 2.5))
        lines.append(
            f"  {q['label']:<11} {format_indian_count(q['beneficiaries']):>9}  "
            f"{q['share_of_direct_pct']:5.1f}%  {bar}"
        )

    rows = sorted(res["states"], key=lambda r: r["gross_cr"], reverse=True)
    if not show_all_states and len(rows) > 10:
        rows = rows[:10]
        hdr = "Top 10 States/UTs by Annual Gross Cost (use --states for all 36):"
    else:
        hdr = f"State/UT Breakdown ({len(rows)} jurisdiction{'s' if len(rows) != 1 else ''}):"
    lines += ["-" * 78, hdr]
    lines.append(f"  {'Code':<4} {'State/UT':<21} {'Benef.':>9} {'Excl.':>9} {'Cov%':>6} {'Gross ₹Cr':>12} {'Leak%':>6}")
    for r in rows:
        lines.append(
            f"  {r['code']:<4} {r['name'][:21]:<21} {format_indian_count(r['beneficiaries']):>9} "
            f"{format_indian_count(r['excluded']):>9} {r['coverage_pct']:5.1f}% "
            f"{r['gross_cr']:12,.0f} {r['eff_leakage_pct']:5.1f}%"
        )
    if res["diagnostics"]:
        lines += ["-" * 78, "Automated Policy Diagnostics:"]
        for d in res["diagnostics"]:
            lines.append(f"  [{d['level'].upper()}] {d['title']}: {d['text']}")
    lines += ["-" * 78, DISCLAIMER_FULL, "=" * 78]
    return "\n".join(lines)


def render_text_compare(cmp_data: Dict[str, Any]) -> str:
    ra, rb = cmp_data["a"], cmp_data["b"]
    ta, tb = ra["totals"], rb["totals"]
    d = cmp_data["deltas"]
    ov = cmp_data["overlap"]
    lines = [
        "=" * 84,
        f"{PROJECT_NAME} ({PROJECT_TAMIL}) — SCHEME COMPARISON (A vs B)",
        f"DISCLAIMER: {DISCLAIMER_SHORT}",
        "=" * 84,
        f"Scheme A: {ra['scheme']['name']}",
        f"  {format_scheme_summary(ra['scheme'])}",
        f"Scheme B: {rb['scheme']['name']}",
        f"  {format_scheme_summary(rb['scheme'])}",
        f"Scope: {ra['state_filter']} | Seed: {ra['seed']} | Same cohort n={ra['sample_n']:,} synthetic adults",
        "-" * 84,
        f"  {'Metric':<28} {'Scheme A':>16} {'Scheme B':>16} {'Delta (B-A)':>18}",
        f"  {'Beneficiaries':<28} {format_indian_count(ta['beneficiaries']):>16} {format_indian_count(tb['beneficiaries']):>16} {format_indian_count(d['beneficiaries']):>18}",
        f"  {'Excluded Eligible':<28} {format_indian_count(ta['excluded']):>16} {format_indian_count(tb['excluded']):>16} {format_indian_count(d['excluded']):>18}",
        f"  {'Annual Gross Cost':<28} {format_inr_cr(ta['gross_cr']):>16} {format_inr_cr(tb['gross_cr']):>16} {format_inr_cr(d['gross_cr']):>18}",
        f"  {'Direct to Citizens':<28} {format_inr_cr(ta['direct_cr']):>16} {format_inr_cr(tb['direct_cr']):>16} {format_inr_cr(d['direct_cr']):>18}",
        f"  {'Estimated Leakage':<28} {format_inr_cr(ta['leakage_cr']):>16} {format_inr_cr(tb['leakage_cr']):>16} {format_inr_cr(d['leakage_cr']):>18}",
        f"  {'Admin Overhead':<28} {format_inr_cr(ta['admin_cr']):>16} {format_inr_cr(tb['admin_cr']):>16} {format_inr_cr(d['admin_cr']):>18}",
        f"  {'Coverage (% of scope)':<28} {ta['coverage_pct']:15.2f}% {tb['coverage_pct']:15.2f}% {d['coverage_pp']:+16.2f}pp",
        f"  {'Bottom-40% Benefit Share':<28} {ta['bottom40_share_pct']:15.1f}% {tb['bottom40_share_pct']:15.1f}% {d['bottom40_share_pp']:+16.1f}pp",
        f"  {'Delivery Efficiency':<28} {ta['delivery_efficiency_pct']:15.1f}% {tb['delivery_efficiency_pct']:15.1f}% {d['delivery_efficiency_pp']:+16.1f}pp",
        "-" * 84,
        "Excluded Eligible by Cause (mutually exclusive — A vs B):",
        f"  {'Cause':<28} {'Scheme A':>16} {'Scheme B':>16} {'Delta (B-A)':>18}",
    ]
    for ca, cb in zip(ra["exclusion_causes"], rb["exclusion_causes"]):
        lines.append(
            f"  {ca['label']:<28} {format_indian_count(ca['count']):>16} "
            f"{format_indian_count(cb['count']):>16} {format_indian_count(cb['count'] - ca['count']):>18}"
        )
    lines += [
        f"  {'Total Excluded':<28} {format_indian_count(ta['excluded']):>16} {format_indian_count(tb['excluded']):>16} {format_indian_count(d['excluded']):>18}",
        "-" * 84,
        "Counterfactual Overlap (exact same synthetic adults):",
        f"  Covered by Both A & B : {format_indian_count(ov['both'])}",
        f"  Scheme A Only (lose)  : {format_indian_count(ov['a_only'])}",
        f"  Scheme B Only (gain)  : {format_indian_count(ov['b_only'])}",
        f"  Neither Scheme        : {format_indian_count(ov['neither'])}",
        "-" * 84,
        DISCLAIMER_FULL,
        "=" * 84,
    ]
    return "\n".join(lines)


def export_csv(res: Dict[str, Any], path: str) -> None:
    fields = [
        "code", "name", "type", "region", "sample_n", "illustrative_pop_m",
        "adult_scope", "eligible", "beneficiaries", "excluded",
        "excl_doc", "excl_auth", "excl_bank", "excl_dist",
        "excl_doc_pct_excl", "excl_auth_pct_excl", "excl_bank_pct_excl", "excl_dist_pct_excl",
        "excl_doc_pct_elig", "excl_auth_pct_elig", "excl_bank_pct_elig", "excl_dist_pct_elig",
        "coverage_pct", "exclusion_rate_pct", "direct_cr", "leakage_cr",
        "admin_cr", "gross_cr", "eff_leakage_pct", "leakage_share_of_gross_pct",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in res["states"]:
            writer.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()})


def render_policy_brief_html(res: Dict[str, Any], cmp_data: Optional[Dict[str, Any]] = None) -> str:
    """Render a standalone, offline, one-page A4 printable policy brief."""
    today = dt.date.today().isoformat()
    esc = html.escape
    t = res["totals"]
    s = res["scheme"]
    top_states = sorted(res["states"], key=lambda r: r["gross_cr"], reverse=True)[:8]
    max_gross = max((r["gross_cr"] for r in top_states), default=1.0) or 1.0

    state_bars_svg = []
    for idx, st in enumerate(top_states):
        y = idx * 21
        w = max(2.0, (st["gross_cr"] / max_gross) * 195.0)
        state_bars_svg.append(
            f'<text x="0" y="{y + 13}" font-size="10" fill="#1e293b">{esc(st["code"])} · {esc(st["name"][:14])}</text>'
            f'<rect x="112" y="{y + 3}" width="{w:.1f}" height="12" rx="2" fill="#0f766e"/>'
            f'<text x="{116 + w:.1f}" y="{y + 13}" font-size="9.5" fill="#334155">{esc(format_inr_cr(st["gross_cr"]))}</text>'
        )

    q_bars_svg = []
    for qi, q in enumerate(res["quintiles"]):
        x = qi * 54 + 14
        h = max(2.0, (q["share_of_direct_pct"] / 60.0) * 90.0)
        h = min(h, 95.0)
        y = 104 - h
        fill = "#0f766e" if qi < 2 else ("#64748b" if qi < 4 else "#b45309")
        q_bars_svg.append(
            f'<rect x="{x}" y="{y:.1f}" width="34" height="{h:.1f}" rx="2" fill="{fill}"/>'
            f'<text x="{x + 17}" y="{y - 4:.1f}" text-anchor="middle" font-size="9" fill="#0f172a">{q["share_of_direct_pct"]:.1f}%</text>'
            f'<text x="{x + 17}" y="118" text-anchor="middle" font-size="9" fill="#475569">Q{qi + 1}</text>'
        )

    compare_block = ""
    if cmp_data is not None:
        rb = cmp_data["b"]
        tb = rb["totals"]
        dl = cmp_data["deltas"]
        ov = cmp_data["overlap"]
        compare_block = f"""
        <section class="card">
          <h2>Scheme A vs Scheme B Head-to-Head (Same Seed Cohort)</h2>
          <table>
            <thead><tr><th>Metric</th><th>Scheme A: {esc(s['name'])}</th><th>Scheme B: {esc(rb['scheme']['name'])}</th><th>Δ (B − A)</th></tr></thead>
            <tbody>
              <tr><td>Beneficiaries</td><td>{esc(format_indian_count(t['beneficiaries']))}</td><td>{esc(format_indian_count(tb['beneficiaries']))}</td><td>{esc(format_indian_count(dl['beneficiaries']))}</td></tr>
              <tr><td>Excluded Eligible</td><td>{esc(format_indian_count(t['excluded']))}</td><td>{esc(format_indian_count(tb['excluded']))}</td><td>{esc(format_indian_count(dl['excluded']))}</td></tr>
              <tr><td>Annual Gross Cost</td><td>{esc(format_inr_cr(t['gross_cr']))}</td><td>{esc(format_inr_cr(tb['gross_cr']))}</td><td>{esc(format_inr_cr(dl['gross_cr']))}</td></tr>
              <tr><td>Est. Leakage</td><td>{esc(format_inr_cr(t['leakage_cr']))}</td><td>{esc(format_inr_cr(tb['leakage_cr']))}</td><td>{esc(format_inr_cr(dl['leakage_cr']))}</td></tr>
              <tr><td>Bottom-40% Share</td><td>{t['bottom40_share_pct']:.1f}%</td><td>{tb['bottom40_share_pct']:.1f}%</td><td>{dl['bottom40_share_pp']:+.1f} pp</td></tr>
            </tbody>
          </table>
          <p class="small">Counterfactual overlap: Both A&amp;B = <b>{esc(format_indian_count(ov['both']))}</b> · A only = <b>{esc(format_indian_count(ov['a_only']))}</b> · B only = <b>{esc(format_indian_count(ov['b_only']))}</b> · Neither = <b>{esc(format_indian_count(ov['neither']))}</b>.</p>
        </section>"""

    excl_causes = res["exclusion_causes"]
    excl_total = t["excluded"]
    excl_stacked_svg = []
    cur_x = 0.0
    for c in excl_causes:
        seg_w = (c["count"] / excl_total * 240.0) if excl_total > 0 else 0.0
        if seg_w > 0:
            excl_stacked_svg.append(
                f'<rect x="{cur_x:.2f}" y="2" width="{seg_w:.2f}" height="14" fill="{c["color"]}"/>'
            )
            cur_x += seg_w
    if excl_total <= 0:
        excl_stacked_svg.append('<rect x="0" y="2" width="240" height="14" rx="2" fill="#e2e8f0"/>')
    cause_bar_max = max((c["count"] for c in excl_causes), default=1.0) or 1.0
    cause_bars_svg = []
    for ci, c in enumerate(excl_causes):
        cy = 24 + ci * 18
        cw = (c["count"] / cause_bar_max * 100.0) if c["count"] > 0 else 0.0
        cause_bars_svg.append(
            f'<text x="0" y="{cy + 9}" font-size="8.3" fill="#1e293b">{esc(c["short"])}</text>'
            f'<rect x="88" y="{cy + 1}" width="100" height="9" rx="2" fill="#f1f5f9"/>'
            f'<rect x="88" y="{cy + 1}" width="{cw:.1f}" height="9" rx="2" fill="{c["color"]}"/>'
            f'<text x="193" y="{cy + 9}" font-size="8.2" fill="#334155">{c["share_of_excluded_pct"]:.1f}%</text>'
        )
    cause_rows_html = "".join(
        f'<tr><td><span style="display:inline-block;width:7px;height:7px;border-radius:2px;background:{c["color"]};margin-right:4px;vertical-align:middle;"></span>{esc(c["label"])}</td>'
        f'<td>{esc(format_indian_count(c["count"]))}</td>'
        f'<td>{c["share_of_excluded_pct"]:.1f}%</td>'
        f'<td>{c["share_of_eligible_pct"]:.2f}%</td>'
        f'<td>{c["rate_pct"]:.1f}%</td></tr>'
        for c in excl_causes
    )
    cause_total_pct = 100.0 if excl_total > 0 else 0.0
    cause_base_sum = sum(c["rate_pct"] for c in excl_causes)
    cause_top = max(excl_causes, key=lambda c: c["count"]) if excl_total > 0 else None
    cause_sub = f"{t['exclusion_rate_pct']:.1f}% · Top: {cause_top['short']}" if cause_top else "0.0% excluded"
    excl_rates_str = f"{s['excl_doc']:.1f}/{s['excl_auth']:.1f}/{s['excl_bank']:.1f}/{s['excl_dist']:.1f}%"

    diag_items = "".join(
        f'<li><b>{esc(d["title"])}:</b> {esc(d["text"])}</li>' for d in res["diagnostics"]
    )
    table_rows = "".join(
        f'<tr><td>{esc(r["code"])}</td><td>{esc(r["name"])}</td><td>{esc(format_indian_count(r["beneficiaries"]))}</td>'
        f'<td>{esc(format_indian_count(r["excluded"]))}</td><td>{r["coverage_pct"]:.1f}%</td>'
        f'<td>{esc(format_inr_cr(r["gross_cr"]))}</td><td>{r["eff_leakage_pct"]:.1f}%</td></tr>'
        for r in top_states[:6]
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Uraikal Policy Brief — {esc(s['name'])}</title>
<style>
  @page {{ size: A4 portrait; margin: 10mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #0f172a; margin: 0; padding: 14px; background: #fff; font-size: 11px; line-height: 1.38; }}
  header {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 3px solid #b45309; padding-bottom: 8px; margin-bottom: 8px; }}
  h1 {{ font-size: 20px; margin: 0; color: #0f1b2d; }}
  .tamil {{ color: #b45309; font-weight: 600; font-size: 16px; }}
  .tag {{ font-size: 11px; color: #475569; margin-top: 2px; }}
  .meta {{ text-align: right; font-size: 9.5px; color: #475569; }}
  .banner {{ background: #fef3c7; border: 1px solid #d97706; color: #78350f; padding: 5px 8px; border-radius: 4px; font-size: 9.5px; font-weight: 600; margin-bottom: 9px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 7px; margin-bottom: 9px; }}
  .kpi {{ border: 1px solid #cbd5e1; border-top: 3px solid #0f766e; border-radius: 4px; padding: 6px 8px; }}
  .kpi.warn {{ border-top-color: #b91c1c; }}
  .kpi.gold {{ border-top-color: #b45309; }}
  .kpi .lbl {{ font-size: 8.5px; text-transform: uppercase; letter-spacing: .04em; color: #475569; }}
  .kpi .val {{ font-size: 15px; font-weight: 700; margin: 2px 0; font-variant-numeric: tabular-nums; }}
  .kpi .sub {{ font-size: 8.5px; color: #64748b; }}
  .grid2 {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 7px; margin-bottom: 6px; }}
  .cause-grid {{ display: grid; grid-template-columns: 1fr 1.35fr; gap: 9px; align-items: center; }}
  .card {{ border: 1px solid #e2e8f0; border-radius: 4px; padding: 5.5px 8px; margin-bottom: 6px; }}
  h2 {{ font-size: 9.5px; text-transform: uppercase; letter-spacing: .05em; color: #0f1b2d; margin: 0 0 4px; border-bottom: 1px solid #e2e8f0; padding-bottom: 2px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 8.9px; font-variant-numeric: tabular-nums; }}
  th, td {{ padding: 2.2px 4px; border-bottom: 1px solid #e2e8f0; text-align: left; }}
  th {{ background: #f8fafc; font-weight: 600; }}
  tr.tot td {{ font-weight: 700; background: #f8fafc; border-bottom: 0; }}
  ul {{ margin: 4px 0 0 15px; padding: 0; font-size: 10px; }}
  li {{ margin-bottom: 2.5px; }}
  .small {{ font-size: 9px; color: #475569; margin: 4px 0 0; }}
  footer {{ border-top: 1px solid #cbd5e1; padding-top: 5px; margin-top: 6px; font-size: 8.5px; color: #475569; display: flex; justify-content: space-between; gap: 10px; }}
  @media print {{ body {{ padding: 0; }} .noprint {{ display: none; }} }}
  .noprint {{ margin-bottom: 8px; text-align: right; }}
  .noprint button {{ background: #0f1b2d; color: #fff; border: 0; padding: 6px 12px; border-radius: 4px; cursor: pointer; font-weight: 600; }}
</style>
</head>
<body>
<div class="noprint"><button onclick="window.print()">Print / Save as PDF</button></div>
<header>
  <div>
    <h1>Uraikal <span class="tamil">உரைகல்</span> — Pre-Launch Policy Brief</h1>
    <div class="tag">{esc(TAGLINE)} · Proposed Scheme: <b>{esc(s['name'])}</b></div>
  </div>
  <div class="meta">Date: {today}<br>Scope: {esc(res['state_filter'])} · Seed: {res['seed']}<br>Sample: {res['sample_n']:,} synthetic adults</div>
</header>
<div class="banner">⚠ ILLUSTRATIVE SIMULATION — Synthetic microdata only (zero PII). Not official Census, MoSPI, PLFS, SECC, or Government of India statistics.</div>
<div class="card">
  <h2>Scheme Parameters</h2>
  <table><tr>
    <th>Target Group</th><th>Residence</th><th>Age</th><th>Benefit/Mo</th><th>Income Cap</th><th>Leak</th><th>Admin</th><th>Excl. (D/A/B/Di)</th><th>Barrier</th>
  </tr><tr>
    <td>{esc(GROUPS[s['group']])}</td><td>{esc(s['residence'].capitalize())}</td><td>{s['min_age']}–{s['max_age']}</td>
    <td>₹{s['amount']:,.0f}</td><td>{'Universal' if s['income_cap'] <= 0 else f"₹{s['income_cap']:,}/mo"}</td>
    <td>{s['leakage']:.1f}%</td><td>{s['admin']:.1f}%</td><td>{excl_rates_str}</td><td>{s['barrier']:.1f}×</td>
  </tr></table>
</div>
<div class="kpis">
  <div class="kpi warn"><div class="lbl">Excluded Eligible</div><div class="val">{esc(format_indian_count(t['excluded']))}</div><div class="sub">{esc(cause_sub)}</div></div>
  <div class="kpi"><div class="lbl">Beneficiaries</div><div class="val">{esc(format_indian_count(t['beneficiaries']))}</div><div class="sub">{t['coverage_pct']:.1f}% of scope</div></div>
  <div class="kpi gold"><div class="lbl">Annual Gross Cost</div><div class="val">{esc(format_inr_cr(t['gross_cr']))}</div><div class="sub">{esc(format_inr_cr(t['monthly_gross_cr']))}/mo</div></div>
  <div class="kpi warn"><div class="lbl">Leakage + Admin</div><div class="val">{esc(format_inr_cr(t['leakage_cr'] + t['admin_cr']))}</div><div class="sub">{t['delivery_efficiency_pct']:.1f}% net efficiency</div></div>
  <div class="kpi"><div class="lbl">Bottom-40% Share</div><div class="val">{t['bottom40_share_pct']:.1f}%</div><div class="sub">Q5 share: {t['top20_share_pct']:.1f}%</div></div>
</div>
<div class="card">
  <h2>Excluded Eligible by Cause (Mutually Exclusive — Zero Double-Counting)</h2>
  <div class="cause-grid">
    <svg width="100%" viewBox="0 0 240 96" role="img" aria-label="Excluded eligible breakdown by cause">{''.join(excl_stacked_svg)}{''.join(cause_bars_svg)}</svg>
    <table>
      <thead><tr><th>Cause</th><th>Excluded</th><th>% Excl</th><th>% Elig</th><th>Base</th></tr></thead>
      <tbody>{cause_rows_html}<tr class="tot"><td>Total Excluded</td><td>{esc(format_indian_count(excl_total))}</td><td>{cause_total_pct:.1f}%</td><td>{t['exclusion_rate_pct']:.2f}%</td><td>{cause_base_sum:.1f}%</td></tr></tbody>
    </table>
  </div>
  <p class="small">Each excluded synthetic adult is assigned to exactly one cause lane; cause counts sum to total excluded. Rates scaled by illustrative state/rural/income risk ÷ {EXCLUSION_RISK_REF:.2f} × barrier ({s['barrier']:.1f}×).</p>
</div>
{compare_block}
<div class="grid2">
  <div class="card">
    <h2>Top States/UTs by Annual Gross Cost</h2>
    <svg width="100%" viewBox="0 0 385 {len(top_states) * 21 + 4}">{''.join(state_bars_svg)}</svg>
  </div>
  <div class="card">
    <h2>Income Quintile Benefit Share (Q1 = Poorest)</h2>
    <svg width="100%" viewBox="0 0 285 128">{''.join(q_bars_svg)}</svg>
  </div>
</div>
<div class="card">
  <h2>Top State/UT Snapshot (Illustrative Weighted Estimates)</h2>
  <table>
    <thead><tr><th>Code</th><th>State/UT</th><th>Beneficiaries</th><th>Excluded</th><th>Coverage</th><th>Gross Cost</th><th>Eff. Leakage</th></tr></thead>
    <tbody>{table_rows}</tbody>
  </table>
</div>
<div class="card">
  <h2>Automated Pre-Launch Diagnostics</h2>
  <ul>{diag_items}</ul>
</div>
<footer>
  <div><b>Methodology:</b> Stratified synthetic adults (18–85) across 36 Indian states &amp; UTs using deterministic Mulberry32 PRNG. 4 mutually exclusive exclusion lanes scaled by state/rural/income risk ÷ {EXCLUSION_RISK_REF:.2f} × barrier. Direct = Beneficiaries × Amount × 12; Leakage = Direct × min(0.60, base × state risk); Admin = (Direct + Leakage) × admin%.</div>
  <div><b>Prior Art Credit:</b> BharatSim (Ashoka University + Thoughtworks) for synthetic populations in India.<br><b>Engine:</b> Uraikal v{ENGINE_VERSION} · Offline zero-dependency.</div>
</footer>
</body></html>"""


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="uraikal",
        description=f"{PROJECT_NAME} ({PROJECT_TAMIL}) — {TAGLINE} (Offline synthetic microsimulation CLI)",
    )
    p.add_argument("--preset", choices=list(PRESETS), default="women_farmers_dbt", help="Scheme A preset archetype")
    p.add_argument("--name", help="Custom name for Scheme A")
    p.add_argument("--group", choices=list(GROUPS), help="Target group override for Scheme A")
    p.add_argument("--amount", type=float, help="Monthly benefit in INR for Scheme A")
    p.add_argument("--income-cap", type=int, help="Monthly household income cap in INR (0 = universal)")
    p.add_argument("--residence", choices=["all", "rural", "urban"], help="Residence filter for Scheme A")
    p.add_argument("--min-age", type=int, help="Minimum age (18-85) for Scheme A")
    p.add_argument("--max-age", type=int, help="Maximum age (18-85) for Scheme A")
    p.add_argument("--leakage", type=float, help="National baseline leakage %% for Scheme A")
    p.add_argument("--admin", type=float, help="Admin overhead %% for Scheme A")
    p.add_argument("--barrier", type=float, help="Overall access/e-KYC barrier multiplier scaling all 4 causes (0.0-2.5, default 1.0)")
    p.add_argument("--excl-doc", type=float, help="Missing document exclusion rate %% (0-25, default 5.0)")
    p.add_argument("--excl-auth", type=float, help="Failed authentication exclusion rate %% (0-25, default 3.5)")
    p.add_argument("--excl-bank", type=float, help="Dormant / unbanked account exclusion rate %% (0-25, default 3.5)")
    p.add_argument("--excl-dist", type=float, help="Distance / awareness exclusion rate %% (0-25, default 2.6)")

    p.add_argument("--compare-preset", choices=list(PRESETS), help="Enable A vs B comparison using this Scheme B preset")
    p.add_argument("--b-name", help="Custom name for Scheme B")
    p.add_argument("--b-group", choices=list(GROUPS))
    p.add_argument("--b-amount", type=float)
    p.add_argument("--b-income-cap", type=int)
    p.add_argument("--b-residence", choices=["all", "rural", "urban"])
    p.add_argument("--b-min-age", type=int)
    p.add_argument("--b-max-age", type=int)
    p.add_argument("--b-leakage", type=float)
    p.add_argument("--b-admin", type=float)
    p.add_argument("--b-barrier", type=float)
    p.add_argument("--b-excl-doc", type=float)
    p.add_argument("--b-excl-auth", type=float)
    p.add_argument("--b-excl-bank", type=float)
    p.add_argument("--b-excl-dist", type=float)

    p.add_argument("--state", default="ALL", help="2-letter state/UT code or ALL (default: ALL)")
    p.add_argument("--seed", type=int, default=DEFAULT_SEED, help=f"Deterministic seed (default: {DEFAULT_SEED})")
    p.add_argument("--agents", type=int, default=DEFAULT_AGENTS, help=f"Synthetic agent count (default: {DEFAULT_AGENTS})")
    p.add_argument("--states", action="store_true", help="Print all 36 states/UTs in CLI report")
    p.add_argument("--json", action="store_true", help="Output structured JSON")
    p.add_argument("--export-csv", metavar="PATH", help="Write state/UT table to CSV")
    p.add_argument("--export-brief", metavar="PATH", help="Write standalone one-page printable HTML policy brief")
    p.add_argument("--list-presets", action="store_true", help="List built-in illustrative archetypes")
    p.add_argument("--list-states", action="store_true", help="List all 36 state/UT codes and illustrative weights")
    return p


_SCHEME_KEYS = (
    "name", "group", "amount", "income_cap", "residence", "min_age", "max_age",
    "leakage", "admin", "barrier", "excl_doc", "excl_auth", "excl_bank", "excl_dist",
)


def _apply_overrides(base: Dict[str, Any], args: argparse.Namespace, prefix: str = "") -> Dict[str, Any]:
    s = dict(base)
    for key in _SCHEME_KEYS:
        val = getattr(args, f"{prefix}{key}", None)
        if val is not None:
            s[key] = val
    return s


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_presets:
        print(f"{PROJECT_NAME} ({PROJECT_TAMIL}) — Illustrative Scheme Archetypes (not official budgets):")
        for k, v in PRESETS.items():
            print(f"  {k:<20} {v['name']:<26} {format_scheme_summary(v)}")
        return 0

    if args.list_states:
        tot_p = sum(s["popM"] for s in STATES)
        tot_a = sum(s["popM"] * s["adultShare"] for s in STATES)
        ml = sum(s["popM"] * s["adultShare"] * s["leakageRisk"] for s in STATES) / tot_a
        print(f"All 36 Jurisdictions (ILLUSTRATIVE weights; total ~{tot_p:.1f}M, adults ~{tot_a:.1f}M, mean leakage risk {ml:.3f}):")
        print(f"  {'Code':<4} {'Name':<22} {'Type':<6} {'PopM':>6} {'Adult%':>7} {'Rural%':>7} {'Agri%':>6} {'MedInc':>7} {'LeakX':>6}")
        for s in STATES:
            print(
                f"  {s['code']:<4} {s['name']:<22} {s['type']:<6} {s['popM']:6.2f} "
                f"{s['adultShare']*100:6.1f}% {s['ruralShare']*100:6.1f}% {s['agriShare']*100:5.1f}% "
                f"₹{s['medianIncome']:>6} {s['leakageRisk']:6.2f}"
            )
        return 0

    if args.agents < 1000:
        print("Error: --agents must be >= 1000.", file=sys.stderr)
        return 2

    pop = generate_population(seed=args.seed, n_agents=args.agents)
    scheme_a = _apply_overrides(PRESETS[args.preset], args, prefix="")

    has_b = args.compare_preset is not None or any(
        getattr(args, f"b_{k}", None) is not None for k in _SCHEME_KEYS
    )

    try:
        if has_b:
            base_b = PRESETS[args.compare_preset or "universal_farmers"]
            scheme_b = _apply_overrides(base_b, args, prefix="b_")
            cmp_data = compare_schemes(pop, scheme_a, scheme_b, args.state)
            res = cmp_data["a"]
        else:
            cmp_data = None
            res = evaluate_scheme(pop, scheme_a, args.state)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.export_csv:
        export_csv(res, args.export_csv)
        if not args.json:
            print(f"Exported CSV: {args.export_csv}", file=sys.stderr)

    if args.export_brief:
        brief_html = render_policy_brief_html(res, cmp_data)
        with open(args.export_brief, "w", encoding="utf-8") as f:
            f.write(brief_html)
        if not args.json:
            print(f"Exported printable policy brief: {args.export_brief}", file=sys.stderr)

    if args.json:
        payload = {
            "project": PROJECT_NAME,
            "engine_version": ENGINE_VERSION,
            "disclaimer": DISCLAIMER_FULL,
            "mode": "compare" if cmp_data else "single",
            "population_meta": {
                "seed": pop["seed"],
                "n_agents": pop["n_agents"],
                "illustrative_total_pop_m": round(pop["total_pop_m"], 2),
                "illustrative_adult_pop_m": round(pop["total_adult_m"], 2),
                "quintile_cutoffs_inr": pop["quintile_cutoffs"],
                "mean_leakage_risk": round(pop["mean_leakage_risk"], 4),
            },
            "result": cmp_data if cmp_data else res,
        }
        print(json.dumps(payload, indent=2))
    else:
        print(render_text_compare(cmp_data) if cmp_data else render_text_single(res, show_all_states=args.states))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
