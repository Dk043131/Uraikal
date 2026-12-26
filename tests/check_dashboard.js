#!/usr/bin/env node
/* Dashboard core checks: extracts the pure simulation core from index.html
   (everything before APPLICATION STATE, so no DOM is needed) and asserts
   presets, edge cases, validation, formatting guards, and exact default
   numbers (parity with uraikal.py). Run: node tests/check_dashboard.js */
"use strict";
const fs = require("fs");
const path = require("path");
const assert = require("assert");

const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const m = html.match(/<script[^>]*>([\s\S]*?)<\/script>/);
assert(m, "script block found");
const core = m[1].split("const app = {")[0].replace(/\/\* =+\s*APPLICATION STATE\s*=+ \*\/\s*$/, "");
assert(!/https?:\/\//.test(html.replace(/<!--[\s\S]*?-->/g, "")), "no external URLs (offline)");

// Evaluate core in this context and expose the functions under test.
const api = new Function(
  core +
    "\nreturn { STATES, PRESETS, GROUPS, clamp, normalizeScheme, generatePopulation," +
    " evaluateScheme, compareSchemes, fmtCount, fmtINR, fmtCr, fmtCrShort };"
)();
const { STATES, PRESETS, GROUPS, normalizeScheme, generatePopulation,
        evaluateScheme, compareSchemes, fmtCount, fmtCr } = api;

let passed = 0;
function check(name, fn) { fn(); passed++; console.log("ok -", name); }

check("36 states/UTs", () => assert.strictEqual(STATES.length, 36));
check("6 presets, 6 groups", () => {
  assert.strictEqual(Object.keys(PRESETS).length, 6);
  assert.strictEqual(Object.keys(GROUPS).length, 6);
});
check("normalize clamps negative/huge/inverted/barrier", () => {
  const s = normalizeScheme({ amount: -5000, min_age: 80, max_age: 20, barrier: 99, leakage: 500, admin: -5 });
  assert.strictEqual(s.amount, 0);
  assert.deepStrictEqual([s.min_age, s.max_age], [20, 80]);
  assert.strictEqual(s.barrier, 2.5);
  assert.strictEqual(s.leakage, 50);
  assert.strictEqual(s.admin, 0);
});
check("normalize NaN/inf safe", () => {
  const s = normalizeScheme({ amount: NaN, leakage: Infinity });
  assert(Number.isFinite(s.amount) && Number.isFinite(s.leakage));
});
check("fmt NaN guards", () => {
  assert.strictEqual(fmtCount(NaN), "—");
  assert.strictEqual(fmtCr(Infinity), "—");
  assert.strictEqual(fmtCount(8.93e7), "8.93 Cr");
});
check("accessibility labels present", () => {
  for (const id of ["ctrl-preset", "ctrl-amount", "ctrl-cap", "ctrl-leakage",
                    "ctrl-admin", "ctrl-barrier", "ctrl-state", "ctrl-min-age", "ctrl-max-age"]) {
    assert(new RegExp(`id="${id}"[^>]*aria-label=`).test(html), id + " has aria-label");
  }
});

const pop = generatePopulation(2026, 60000);
check("population 60,000 deterministic", () => {
  const pop2 = generatePopulation(2026, 60000);
  assert.strictEqual(pop.nAgents, 60000);
  assert.strictEqual(pop.income[0], pop2.income[0]);
});
check("default scheme exact numbers (Python parity)", () => {
  const res = evaluateScheme(pop, { ...PRESETS.women_farmers_dbt }, "ALL");
  assert(Math.abs(res.totals.beneficiaries / 1e7 - 8.93) < 0.01, res.totals.beneficiaries);
  assert(Math.abs(res.totals.excluded / 1e7 - 1.53) < 0.01, res.totals.excluded);
  assert(Math.abs(res.totals.gross_cr - 243941) < 5, res.totals.gross_cr);
});
check("all presets finite", () => {
  for (const [name, preset] of Object.entries(PRESETS)) {
    const res = evaluateScheme(pop, { ...preset }, "ALL");
    assert(Number.isFinite(res.totals.gross_cr), name);
    assert(res.totals.gross_cr >= 0, name);
  }
});
check("edge cases never negative/NaN", () => {
  for (const raw of [{ amount: 0 }, { amount: -1000 }, { amount: 100000 },
                     { income_cap: 0 }, { leakage: 100 }, { barrier: 99 },
                     { min_age: 80, max_age: 20 }, { amount: NaN }]) {
    const res = evaluateScheme(pop, { ...PRESETS.women_farmers_dbt, ...raw }, "ALL");
    assert(Number.isFinite(res.totals.gross_cr), JSON.stringify(raw));
    assert(res.totals.gross_cr >= 0, JSON.stringify(raw));
  }
});
check("unknown state throws, valid state works", () => {
  assert.throws(() => evaluateScheme(pop, { ...PRESETS.women_farmers_dbt }, "XX"), /Unknown state/);
  const tn = evaluateScheme(pop, { ...PRESETS.women_farmers_dbt }, "TN");
  assert(tn.totals.beneficiaries > 0);
});
check("compare identical + different", () => {
  const a = { ...PRESETS.women_farmers_dbt };
  assert(compareSchemes(pop, a, { ...a }, "ALL"));
  assert(compareSchemes(pop, a, { ...PRESETS.universal_farmers }, "ALL"));
});

console.log(`\nAll ${passed} dashboard checks passed.`);
