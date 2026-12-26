"""Stdlib unittest suite for uraikal.py. Run: python3 -m unittest discover -s tests -v"""
import json
import math
import os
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
        self.assertAlmostEqual(ben_cr, 8.93, delta=0.01)
        self.assertAlmostEqual(excl_cr, 1.53, delta=0.01)
        self.assertAlmostEqual(gross_cr, 243941, delta=5)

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
        cmp_diff = u.compare_schemes(self.pop, a, dict(u.PRESETS["universal_farmers"]))
        self.assertIsNotNone(cmp_diff)


class TestCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, os.path.join(ROOT, "uraikal.py"), *args],
            capture_output=True, text=True, timeout=120)

    def test_default_run(self):
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("8.93 Cr", r.stdout)
        self.assertIn("2,43,941", r.stdout)

    def test_json_output(self):
        r = self.run_cli("--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout[r.stdout.index("{"):])
        self.assertIsInstance(data, dict)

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
            with open(brief_path, encoding="utf-8") as fh:
                self.assertIn("Uraikal", fh.read())


if __name__ == "__main__":
    unittest.main()
