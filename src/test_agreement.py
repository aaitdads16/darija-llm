#!/usr/bin/env python3
"""Tests for src/agreement.py. Run: python3 -m unittest src.test_agreement
(from repo root) or python3 src/test_agreement.py. Expected values are
hand-computed in the comments, not copied from the implementation."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agreement  # noqa: E402

SYNTHETIC = (pathlib.Path(__file__).resolve().parent.parent
             / "eval" / "panel-pack" / "examples" / "synthetic_filled")


class CohenTest(unittest.TestCase):
    def test_perfect_agreement(self):
        pairs = [("accept", "accept"), ("reject", "reject"), ("correct", "correct")]
        result = agreement.cohen_kappa(pairs)
        self.assertEqual(result["raw_agreement"], 1.0)
        self.assertAlmostEqual(result["kappa"], 1.0)

    def test_hand_computed(self):
        # 4x(a,a), (a,b), (b,a), 4x(b,b): po=0.8, both marginals 50/50,
        # pe=0.5, kappa=(0.8-0.5)/0.5=0.6
        pairs = ([("a", "a")] * 4 + [("a", "b"), ("b", "a")] + [("b", "b")] * 4)
        result = agreement.cohen_kappa(pairs)
        self.assertAlmostEqual(result["raw_agreement"], 0.8)
        self.assertAlmostEqual(result["kappa"], 0.6)

    def test_single_label_kappa_undefined(self):
        result = agreement.cohen_kappa([("accept", "accept")] * 5)
        self.assertEqual(result["raw_agreement"], 1.0)
        self.assertIsNone(result["kappa"])

    def test_empty(self):
        self.assertIsNone(agreement.cohen_kappa([])["kappa"])


class FleissTest(unittest.TestCase):
    def test_hand_computed(self):
        # Items [a,a],[a,b],[b,b],[a,a]: P = 1,0,1,1 -> P_bar=0.75.
        # Prevalence a=5/8, b=3/8 -> Pe=0.625^2+0.375^2=0.53125.
        # kappa=(0.75-0.53125)/(1-0.53125)=0.46666...
        ratings = {"i1": ["a", "a"], "i2": ["a", "b"],
                   "i3": ["b", "b"], "i4": ["a", "a"]}
        result = agreement.fleiss_kappa(ratings)
        self.assertAlmostEqual(result["raw_agreement"], 0.75)
        self.assertAlmostEqual(result["kappa"], 0.4666667, places=6)

    def test_variable_rater_counts_and_singletons_skipped(self):
        ratings = {"i1": ["a", "a", "a"], "i2": ["b"], "i3": ["a", "b"]}
        result = agreement.fleiss_kappa(ratings)
        self.assertEqual(result["n_items"], 2)  # i2 skipped (<2 ratings)

    def test_single_label_kappa_undefined(self):
        result = agreement.fleiss_kappa({"i1": ["accept", "accept"],
                                         "i2": ["accept", "accept"]})
        self.assertEqual(result["raw_agreement"], 1.0)
        self.assertIsNone(result["kappa"])


class SyntheticExampleTest(unittest.TestCase):
    """The shipped synthetic filled example must keep producing the numbers
    documented in eval/panel-pack/examples/synthetic_filled/README.md."""

    def test_synthetic_filled_example(self):
        files = sorted(SYNTHETIC.glob("reviewer_*.csv"))
        self.assertEqual(len(files), 4)
        result = agreement.analyse(files, "verdict")
        self.assertEqual(result["overall_fleiss"]["n_items"], 19)  # 1 blank verdict
        self.assertAlmostEqual(result["overall_fleiss"]["raw_agreement"], 15 / 19)
        self.assertAlmostEqual(result["overall_fleiss"]["kappa"], 0.654, places=3)
        self.assertEqual(result["disagreement_item_ids"],
                         ["SYN-04", "SYN-07", "SYN-10", "SYN-14"])
        self.assertEqual(result["completeness"]["C"]["blank"], 1)
        self.assertIn("regional", result["per_task_fleiss"])


if __name__ == "__main__":
    unittest.main()
