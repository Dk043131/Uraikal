"""Stdlib unittest suite for uraikal.py. Run: python3 -m unittest discover -s tests -v"""
import csv
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import uraikal as u  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


class TestNormalize(unittest.TestCase):
    def test_clamps_negative_amount(self):
        self.assertEqual(u.normalize_scheme({"amount": -5000})["amount"], 0.0)

    def test_clamps_huge_amount(self):
        self.assertEqual(u.normalize_scheme({"amount": 10**9})["amount"], 50000.0)

    def test_inverted_age_band_swapped(self):
        s = u.normalize_scheme({"min_age": 80, "max_age": 20})
        self.assertEqual((s["min_age"], s["max_age"]), (20, 80))

    def test_age_clamped_18_85(self):
        s = u.normalize_scheme({"min_age": 5, "max_age": 200})
        self.assertEqual((s["min_age"], s["max_age"]), (18, 85))

    def test_barrier_leakage_admin_clamped(self):
        s = u.normalize_scheme({"barrier": 99, "leakage": 500, "admin": -5})
        self.assertEqual(s["barrier"], 2.5)
        self.assertEqual(s["leakage"], 50.0)
        self.assertEqual(s["admin"], 0.0)

    def test_exclusion_cause_rates_clamped_and_defaults(self):
        defaults = u.normalize_scheme({})
        self.assertEqual(defaults["excl_doc"], 5.0)
        self.assertEqual(defaults["excl_auth"], 3.5)
        self.assertEqual(defaults["excl_bank"], 3.5)
        self.assertEqual(defaults["excl_dist"], 2.6)

        clamped = u.normalize_scheme({
            "excl_doc": -10,
            "excl_auth": 99,
            "excl_bank": float("nan"),
            "excl_dist": float("inf"),
        })
        self.assertEqual(clamped["excl_doc"], 0.0)
        self.assertEqual(clamped["excl_auth"], 25.0)
        self.assertTrue(math.isfinite(clamped["excl_bank"]))
        self.assertTrue(math.isfinite(clamped["excl_dist"]))
        self.assertEqual(clamped["excl_bank"], 0.0)
        self.assertEqual(clamped["excl_dist"], 0.0)

        with_none = u.normalize_scheme({"excl_doc": None, "excl_auth": None, "excl_bank": None, "excl_dist": None})
        self.assertEqual((with_none["excl_doc"], with_none["excl_auth"], with_none["excl_bank"], with_none["excl_dist"]), (5.0, 3.5, 3.5, 2.6))

    def test_nan_and_inf_inputs(self):
        s = u.normalize_scheme({"amount": float("nan"), "leakage": float("inf")})
        self.assertTrue(math.isfinite(s["amount"]))
        self.assertTrue(math.isfinite(s["leakage"]))

    def test_unknown_group_and_residence_raise(self):
        with self.assertRaises(ValueError):
            u.normalize_scheme({"group": "aliens"})
        with self.assertRaises(ValueError):
            u.normalize_scheme({"residence": "moon"})

    def test_negative_income_cap_becomes_universal(self):
        self.assertEqual(u.normalize_scheme({"income_cap": -100})["income_cap"], 0)


class TestFormatting(unittest.TestCase):
    def test_nan_guard(self):
        self.assertEqual(u.format_indian_count(float("nan")), "—")
        self.assertEqual(u.format_inr_cr(float("inf")), "—")

    def test_crore_formatting(self):
        self.assertEqual(u.format_indian_count(8.93e7), "8.93 Cr")
        self.assertIn("2,43,941", u.format_inr_cr(243941))


class TestSimulation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pop = u.generate_population()

    def test_population_size_and_determinism(self):
        pop2 = u.generate_population()
        self.assertEqual(self.pop["n_agents"] if "n_agents" in self.pop else len(self.pop["age"]), 60000)
        self.assertEqual(list(self.pop["income"][:50]), list(pop2["income"][:50]))

    def test_default_scheme_exact_numbers(self):
        res = u.evaluate_scheme(self.pop, dict(u.PRESETS["women_farmers_dbt"]))
        ben_cr = res["totals"]["beneficiaries"] / 1e7
        excl_cr = res["totals"]["excluded"] / 1e7
        gross_cr = res["totals"]["gross_cr"]
        self.assertAlmostEqual(ben_cr, 8.9325, delta=0.005)
        self.assertAlmostEqual(excl_cr, 1.5296, delta=0.005)
        self.assertAlmostEqual(gross_cr, 243876, delta=5)
        by_key = {c["key"]: c for c in res["exclusion_causes"]}
        self.assertAlmostEqual(by_key["doc"]["count"] / 1e7, 0.5259, delta=0.002)
        self.assertAlmostEqual(by_key["auth"]["count"] / 1e7, 0.3757, delta=0.002)
        self.assertAlmostEqual(by_key["bank"]["count"] / 1e7, 0.3512, delta=0.002)
        self.assertAlmostEqual(by_key["dist"]["count"] / 1e7, 0.2769, delta=0.002)

    def test_exclusion_causes_sum_and_mutually_exclusive(self):
        for name, preset in u.PRESETS.items():
            res = u.evaluate_scheme(self.pop, dict(preset))
            t = res["totals"]
            causes = res["exclusion_causes"]
            self.assertEqual(len(causes), 4, name)
            self.assertAlmostEqual(sum(c["count"] for c in causes), t["excluded"], delta=1e-4, msg=name)
            self.assertAlmostEqual(t["beneficiaries"] + t["excluded"], t["eligible"], delta=1e-4, msg=name)
            if t["excluded"] > 0:
                self.assertAlmostEqual(sum(c["share_of_excluded_pct"] for c in causes), 100.0, delta=1e-6, msg=name)
            self.assertAlmostEqual(sum(c["share_of_eligible_pct"] for c in causes), t["exclusion_rate_pct"], delta=1e-6, msg=name)
            for st in res["states"]:
                cause_sum = st["excl_doc"] + st["excl_auth"] + st["excl_bank"] + st["excl_dist"]
                self.assertAlmostEqual(cause_sum, st["excluded"], delta=1e-4, msg=f"{name}.{st['code']}")
                self.assertAlmostEqual(st["beneficiaries"] + st["excluded"], st["eligible"], delta=1e-4, msg=f"{name}.{st['code']}")

    def test_each_exclusion_lever_moves_only_its_cause(self):
        base = dict(u.PRESETS["women_farmers_dbt"])
        base_res = u.evaluate_scheme(self.pop, base)
        base_counts = {c["field"]: c["count"] for c in base_res["exclusion_causes"]}
        for field in ("excl_doc", "excl_auth", "excl_bank", "excl_dist"):
            prev_val = -1.0
            for rate in (0.0, 2.0, 10.0, 25.0):
                mod = dict(base)
                mod[field] = rate
                res = u.evaluate_scheme(self.pop, mod)
                counts = {c["field"]: c["count"] for c in res["exclusion_causes"]}
                for other in ("excl_doc", "excl_auth", "excl_bank", "excl_dist"):
                    if other != field:
                        self.assertEqual(counts[other], base_counts[other], f"{field}={rate} moved {other}")
                if rate == 0.0:
                    self.assertEqual(counts[field], 0.0, f"{field}=0 should give 0")
                self.assertGreaterEqual(counts[field], prev_val, f"{field} not monotonic at {rate}")
                prev_val = counts[field]
                self.assertAlmostEqual(sum(counts.values()), res["totals"]["excluded"], delta=1e-4)
            self.assertGreater(prev_val, 0.0, f"{field}=25 should exclude > 0")

    def test_zero_exclusion_no_nan(self):
        res_zero = u.evaluate_scheme(self.pop, {
            **u.PRESETS["women_farmers_dbt"],
            "excl_doc": 0.0, "excl_auth": 0.0, "excl_bank": 0.0, "excl_dist": 0.0,
        })
        self.assertEqual(res_zero["totals"]["excluded"], 0.0)
        self.assertEqual(res_zero["totals"]["exclusion_rate_pct"], 0.0)
        for c in res_zero["exclusion_causes"]:
            self.assertEqual(c["count"], 0.0)
            self.assertEqual(c["share_of_excluded_pct"], 0.0)
            self.assertEqual(c["share_of_eligible_pct"], 0.0)
        res_bar0 = u.evaluate_scheme(self.pop, {**u.PRESETS["women_farmers_dbt"], "barrier": 0.0})
        self.assertEqual(res_bar0["totals"]["excluded"], 0.0)

    def test_js_python_parity(self):
        if shutil.which("node") is None:
            self.skipTest("node not available")
        scenarios = [
            {"label": "default", "seed": 2026, "n": 60000, "state": "ALL", "scheme": dict(u.PRESETS["women_farmers_dbt"])},
            {"label": "custom_causes", "seed": 2026, "n": 60000, "state": "ALL", "scheme": {
                **u.PRESETS["women_farmers_dbt"], "excl_doc": 12.0, "excl_auth": 0.0, "excl_bank": 7.5, "excl_dist": 1.2, "barrier": 1.3,
            }},
            {"label": "tn_seed12345", "seed": 12345, "n": 30000, "state": "TN", "scheme": dict(u.PRESETS["old_age_pension"])},
        ]
        js_script = r"""
const fs = require("fs");
const html = fs.readFileSync("index.html", "utf8");
const m = html.match(/<script[^>]*>([\s\S]*?)<\/script>/);
const core = m[1].split("const app = {")[0].replace(/\/\* =+\s*APPLICATION STATE\s*=+ \*\/\s*$/, "");
const api = new Function(core + "\nreturn { generatePopulation, evaluateScheme };")();
const scenarios = JSON.parse(process.argv[1]);
const out = scenarios.map(sc => {
  const pop = api.generatePopulation(sc.seed, sc.n);
  const res = api.evaluateScheme(pop, sc.scheme, sc.state);
  return {
    label: sc.label,
    beneficiaries: res.totals.beneficiaries,
    excluded: res.totals.excluded,
    gross_cr: res.totals.gross_cr,
    causes: res.exclusion_causes.map(c => ({ key: c.key, count: c.count, pct_excl: c.share_of_excluded_pct, pct_elig: c.share_of_eligible_pct }))
  };
});
console.log(JSON.stringify(out));
"""
        proc = subprocess.run(
            ["node", "-e", js_script, json.dumps(scenarios)],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        js_results = json.loads(proc.stdout)
        for sc, jr in zip(scenarios, js_results):
            pop = u.generate_population(seed=sc["seed"], n_agents=sc["n"])
            pr = u.evaluate_scheme(pop, sc["scheme"], sc["state"])
            self.assertAlmostEqual(pr["totals"]["beneficiaries"], jr["beneficiaries"], delta=1e-4, msg=sc["label"])
            self.assertAlmostEqual(pr["totals"]["excluded"], jr["excluded"], delta=1e-4, msg=sc["label"])
            self.assertAlmostEqual(pr["totals"]["gross_cr"], jr["gross_cr"], delta=1e-4, msg=sc["label"])
            for pc, jc in zip(pr["exclusion_causes"], jr["causes"]):
                self.assertEqual(pc["key"], jc["key"])
                self.assertAlmostEqual(pc["count"], jc["count"], delta=1e-4, msg=f"{sc['label']}.{pc['key']}")
                self.assertAlmostEqual(pc["share_of_excluded_pct"], jc["pct_excl"], delta=1e-6, msg=f"{sc['label']}.{pc['key']}")
                self.assertAlmostEqual(pc["share_of_eligible_pct"], jc["pct_elig"], delta=1e-6, msg=f"{sc['label']}.{pc['key']}")

    def test_all_presets_finite(self):
        for name, preset in u.PRESETS.items():
            res = u.evaluate_scheme(self.pop, dict(preset))
            for key in ("beneficiaries", "excluded", "gross_cr"):
                self.assertTrue(math.isfinite(res["totals"][key]), f"{name}.{key}")

    def test_all_groups(self):
        for group in u.GROUPS:
            res = u.evaluate_scheme(self.pop, {"group": group, "amount": 1000})
            self.assertGreaterEqual(res["totals"]["beneficiaries"], 0)

    def test_edge_cases(self):
        cases = [
            {"amount": 0}, {"amount": 2000, "income_cap": 0},
            {"amount": 2000, "residence": "urban"},
            {"amount": 2000, "min_age": 65, "max_age": 85},
            {"amount": 2000, "leakage": 0}, {"amount": 2000, "leakage": 100},
            {"amount": 100000}, {"amount": -1000}, {"barrier": 0}, {"barrier": 99},
        ]
        for raw in cases:
            res = u.evaluate_scheme(self.pop, raw)
            self.assertTrue(math.isfinite(res["totals"]["gross_cr"]), str(raw))
            self.assertGreaterEqual(res["totals"]["gross_cr"], 0, str(raw))

    def test_unknown_state_raises(self):
        with self.assertRaises(ValueError):
            u.evaluate_scheme(self.pop, {"amount": 2000}, state_filter="XX")

    def test_state_filter_works(self):
        res = u.evaluate_scheme(self.pop, dict(u.PRESETS["women_farmers_dbt"]), state_filter="TN")
        self.assertGreater(res["totals"]["beneficiaries"], 0)

    def test_36_states(self):
        self.assertEqual(len(u.STATES), 36)

    def test_compare_identical_and_different(self):
        a = dict(u.PRESETS["women_farmers_dbt"])
        cmp_same = u.compare_schemes(self.pop, a, dict(a))
        self.assertIsNotNone(cmp_same)
        for k in ("excl_doc", "excl_auth", "excl_bank", "excl_dist"):
            self.assertEqual(cmp_same["deltas"][k], 0.0)
        cmp_diff = u.compare_schemes(self.pop, a, dict(u.PRESETS["universal_farmers"]))
        self.assertIsNotNone(cmp_diff)
        for k in ("excl_doc", "excl_auth", "excl_bank", "excl_dist"):
            self.assertAlmostEqual(cmp_diff["deltas"][k], cmp_diff["b"]["totals"][k] - cmp_diff["a"]["totals"][k], delta=1e-4)


class TestCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, os.path.join(ROOT, "uraikal.py"), *args],
            capture_output=True, text=True, timeout=120)

    def test_default_run(self):
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("8.93 Cr", r.stdout)
        self.assertIn("1.53 Cr", r.stdout)
        self.assertIn("2,43,876", r.stdout)
        for label in ("Missing document", "Failed authentication", "Dormant / unbanked account", "Distance / awareness"):
            self.assertIn(label, r.stdout)

    def test_json_output(self):
        r = self.run_cli("--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout[r.stdout.index("{"):])
        self.assertIsInstance(data, dict)
        causes = data["result"]["exclusion_causes"]
        self.assertEqual(len(causes), 4)
        self.assertAlmostEqual(sum(c["count"] for c in causes), data["result"]["totals"]["excluded"], delta=1e-4)

    def test_exclusion_cli_flags_and_compare(self):
        r = self.run_cli("--excl-doc", "10", "--excl-auth", "0", "--excl-bank", "2.5", "--excl-dist", "1.0", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout[r.stdout.index("{"):])
        by_key = {c["key"]: c for c in data["result"]["exclusion_causes"]}
        self.assertEqual(by_key["auth"]["count"], 0.0)
        self.assertGreater(by_key["doc"]["count"], by_key["bank"]["count"])
        rc = self.run_cli("--compare-preset", "universal_farmers", "--b-excl-doc", "1.0", "--b-excl-bank", "8.0")
        self.assertEqual(rc.returncode, 0, rc.stderr)
        self.assertIn("Excluded Eligible by Cause", rc.stdout)

    def test_compare_and_presets_and_states(self):
        self.assertEqual(self.run_cli("--compare-preset", "universal_farmers").returncode, 0)
        self.assertEqual(self.run_cli("--list-presets").returncode, 0)
        self.assertEqual(self.run_cli("--list-states").returncode, 0)

    def test_unknown_state_cli_errors(self):
        r = self.run_cli("--state", "XX")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Unknown state", r.stdout + r.stderr)

    def test_exports(self):
        with tempfile.TemporaryDirectory() as d:
            csv_path = os.path.join(d, "out.csv")
            brief_path = os.path.join(d, "brief.html")
            r = self.run_cli("--export-csv", csv_path, "--export-brief", brief_path)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertGreater(os.path.getsize(csv_path), 100)
            with open(csv_path, encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 36)
            for col in (
                "excl_doc", "excl_auth", "excl_bank", "excl_dist",
                "excl_doc_pct_excl", "excl_auth_pct_excl", "excl_bank_pct_excl", "excl_dist_pct_excl",
                "excl_doc_pct_elig", "excl_auth_pct_elig", "excl_bank_pct_elig", "excl_dist_pct_elig",
            ):
                self.assertIn(col, rows[0])
            for row in rows:
                s_causes = sum(float(row[k]) for k in ("excl_doc", "excl_auth", "excl_bank", "excl_dist"))
                self.assertAlmostEqual(s_causes, float(row["excluded"]), delta=0.002, msg=row["code"])
            with open(brief_path, encoding="utf-8") as fh:
                brief = fh.read()
            self.assertIn("Uraikal", brief)
            self.assertIn("Excluded Eligible by Cause", brief)
            for label in ("Missing document", "Failed authentication", "Dormant / unbanked account", "Distance / awareness"):
                self.assertIn(label, brief)
            self.assertIn("ILLUSTRATIVE SIMULATION", brief)


if __name__ == "__main__":
    unittest.main()
