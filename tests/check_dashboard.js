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
    "\nreturn { STATES, PRESETS, GROUPS, EXCLUSION_CAUSES, clamp, normalizeScheme, generatePopulation," +
    " evaluateScheme, compareSchemes, fmtCount, fmtINR, fmtCr, fmtCrShort };"
)();
const { STATES, PRESETS, GROUPS, EXCLUSION_CAUSES, normalizeScheme, generatePopulation,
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
  const s = normalizeScheme({ amount: NaN, leakage: Infinity, excl_doc: -5, excl_auth: 99, excl_bank: NaN, excl_dist: Infinity });
  assert(Number.isFinite(s.amount) && Number.isFinite(s.leakage));
  assert.strictEqual(s.excl_doc, 0);
  assert.strictEqual(s.excl_auth, 25);
  assert.strictEqual(s.excl_bank, 0);
  assert.strictEqual(s.excl_dist, 0);
  const d = normalizeScheme({});
  assert.deepStrictEqual([d.excl_doc, d.excl_auth, d.excl_bank, d.excl_dist], [5.0, 3.5, 3.5, 2.6]);
});
check("fmt NaN guards", () => {
  assert.strictEqual(fmtCount(NaN), "—");
  assert.strictEqual(fmtCr(Infinity), "—");
  assert.strictEqual(fmtCount(8.93e7), "8.93 Cr");
});
check("accessibility labels present", () => {
  for (const id of ["ctrl-preset", "ctrl-amount", "ctrl-cap", "ctrl-leakage",
                    "ctrl-admin", "ctrl-barrier", "ctrl-excl-doc", "ctrl-excl-auth",
                    "ctrl-excl-bank", "ctrl-excl-dist", "ctrl-state", "ctrl-min-age", "ctrl-max-age"]) {
    assert(new RegExp(`id="${id}"[^>]*aria-label=`).test(html), id + " has aria-label");
  }
  assert(/id="excl-cause-card"/.test(html), "excl-cause-card container present");
  assert(/aria-label="Excluded eligible breakdown chart by cause"/.test(html), "cause chart aria-label present");
});

const pop = generatePopulation(2026, 60000);
check("population 60,000 deterministic", () => {
  const pop2 = generatePopulation(2026, 60000);
  assert.strictEqual(pop.nAgents, 60000);
  assert.strictEqual(pop.income[0], pop2.income[0]);
});
check("default scheme exact numbers (Python parity)", () => {
  const res = evaluateScheme(pop, { ...PRESETS.women_farmers_dbt }, "ALL");
  assert(Math.abs(res.totals.beneficiaries / 1e7 - 8.9325) < 0.005, res.totals.beneficiaries);
  assert(Math.abs(res.totals.excluded / 1e7 - 1.5296) < 0.005, res.totals.excluded);
  assert(Math.abs(res.totals.gross_cr - 243876) < 5, res.totals.gross_cr);
  assert.strictEqual(EXCLUSION_CAUSES.length, 4);
  const byKey = Object.fromEntries(res.exclusion_causes.map(c => [c.key, c]));
  assert(Math.abs(byKey.doc.count / 1e7 - 0.5259) < 0.002, byKey.doc.count);
  assert(Math.abs(byKey.auth.count / 1e7 - 0.3757) < 0.002, byKey.auth.count);
  assert(Math.abs(byKey.bank.count / 1e7 - 0.3512) < 0.002, byKey.bank.count);
  assert(Math.abs(byKey.dist.count / 1e7 - 0.2769) < 0.002, byKey.dist.count);
});
check("exclusion causes sum to total excluded across presets & states", () => {
  for (const [name, preset] of Object.entries(PRESETS)) {
    const res = evaluateScheme(pop, { ...preset }, "ALL");
    const cSum = res.exclusion_causes.reduce((a, c) => a + c.count, 0);
    assert(Math.abs(cSum - res.totals.excluded) < 1e-4, `${name}: ${cSum} vs ${res.totals.excluded}`);
    assert(Math.abs(res.totals.beneficiaries + res.totals.excluded - res.totals.eligible) < 1e-4, name);
    const pctExclSum = res.exclusion_causes.reduce((a, c) => a + c.share_of_excluded_pct, 0);
    const pctEligSum = res.exclusion_causes.reduce((a, c) => a + c.share_of_eligible_pct, 0);
    if (res.totals.excluded > 0) assert(Math.abs(pctExclSum - 100) < 1e-6, name);
    assert(Math.abs(pctEligSum - res.totals.exclusion_rate_pct) < 1e-6, name);
    for (const st of res.states) {
      const sSum = st.excl_doc + st.excl_auth + st.excl_bank + st.excl_dist;
      assert(Math.abs(sSum - st.excluded) < 1e-4, `${name}.${st.code}`);
    }
  }
});
check("each exclusion lever moves only its own cause", () => {
  const base = { ...PRESETS.women_farmers_dbt };
  const baseRes = evaluateScheme(pop, base, "ALL");
  const baseCounts = Object.fromEntries(baseRes.exclusion_causes.map(c => [c.field, c.count]));
  const fields = ["excl_doc", "excl_auth", "excl_bank", "excl_dist"];
  for (const field of fields) {
    let prev = -1;
    for (const rate of [0, 2, 10, 25]) {
      const res = evaluateScheme(pop, { ...base, [field]: rate }, "ALL");
      const counts = Object.fromEntries(res.exclusion_causes.map(c => [c.field, c.count]));
      for (const other of fields) {
        if (other !== field) assert.strictEqual(counts[other], baseCounts[other], `${field}=${rate} moved ${other}`);
      }
      if (rate === 0) assert.strictEqual(counts[field], 0, `${field}=0`);
      assert(counts[field] >= prev, `${field} monotonic at ${rate}`);
      prev = counts[field];
      const total = fields.reduce((a, k) => a + counts[k], 0);
      assert(Math.abs(total - res.totals.excluded) < 1e-4);
    }
    assert(prev > 0, `${field}=25 > 0`);
  }
});
check("zero exclusion produces zero NaN", () => {
  const res = evaluateScheme(pop, { ...PRESETS.women_farmers_dbt, excl_doc: 0, excl_auth: 0, excl_bank: 0, excl_dist: 0 }, "ALL");
  assert.strictEqual(res.totals.excluded, 0);
  assert.strictEqual(res.totals.exclusion_rate_pct, 0);
  for (const c of res.exclusion_causes) {
    assert.strictEqual(c.count, 0);
    assert.strictEqual(c.share_of_excluded_pct, 0);
    assert.strictEqual(c.share_of_eligible_pct, 0);
  }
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
  const same = compareSchemes(pop, a, { ...a }, "ALL");
  assert(same);
  for (const k of ["excl_doc", "excl_auth", "excl_bank", "excl_dist"]) {
    assert.strictEqual(same.deltas[k], 0);
  }
  const diff = compareSchemes(pop, a, { ...PRESETS.universal_farmers }, "ALL");
  assert(diff);
  for (const k of ["excl_doc", "excl_auth", "excl_bank", "excl_dist"]) {
    assert(Math.abs(diff.deltas[k] - (diff.b.totals[k] - diff.a.totals[k])) < 1e-4);
  }
});

console.log(`\nAll ${passed} dashboard checks passed.`);
