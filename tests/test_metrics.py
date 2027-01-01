import unittest

import numpy as np

from segaudit3d.metrics import (
    Counts,
    audit_binary,
    audit_labels,
    binary_metrics,
    component_recovery,
    counts,
    geometry,
    label_coverage,
    threshold_sweep,
)
from segaudit3d.statistics import paired_difference, summarize, summarize_binary


class MetricTests(unittest.TestCase):
    def test_count_oracle(self):
        r = np.array([1, 1, 0, 0]).reshape(2, 2, 1)
        p = np.array([1, 0, 1, 0]).reshape(r.shape)
        self.assertEqual(counts(r, p), Counts(1, 1, 1, 1))
        m = binary_metrics(counts(r, p))
        self.assertEqual(m["dice"], 0.5)
        self.assertAlmostEqual(m["iou"], 1 / 3)
        self.assertEqual(m["balanced_accuracy"], 0.5)

    def test_empty_both(self):
        a = np.zeros((3, 3, 3))
        m = audit_binary(a, a, (1, 1, 1))
        self.assertIsNone(m["dice"])
        self.assertIsNone(m["precision"])
        self.assertIsNone(m["recall"])
        self.assertEqual(m["accuracy"], 1)
        self.assertIsNone(m["hd95_mm"])

    def test_empty_pred(self):
        a = np.ones((2, 2, 2))
        m = audit_binary(a, np.zeros_like(a), (1, 1, 1))
        self.assertEqual(m["dice"], 0)
        self.assertEqual(m["recall"], 0)
        self.assertIsNone(m["precision"])
        self.assertEqual(m["surface_status"], "empty_prediction")

    def test_empty_ref(self):
        a = np.zeros((2, 2, 2))
        m = audit_binary(a, np.ones_like(a), (1, 1, 1))
        self.assertEqual(m["dice"], 0)
        self.assertIsNone(m["recall"])
        self.assertEqual(m["precision"], 0)

    def test_anisotropic_surface(self):
        r = np.zeros((5, 5, 5))
        p = r.copy()
        r[1, 2, 2] = 1
        p[2, 2, 2] = 1
        a = geometry(r, p, (2, 1, 1))
        self.assertEqual(a["hd95_mm"], 2)
        self.assertEqual(a["assd_mm"], 2)

    def test_surface_identity(self):
        r = np.zeros((5, 5, 5))
        r[1:4, 1:4, 1:4] = 1
        a = geometry(r, r, (1, 1, 1))
        self.assertEqual(a["hd95_mm"], 0)
        self.assertEqual(a["assd_mm"], 0)

    def test_boundary_oracle(self):
        r = np.zeros((5, 5, 5))
        p = r.copy()
        r[0, 0, 0] = 1
        p[0, 0, 0] = 1
        p[4, 0, 0] = 1
        # Directed distances [0] / [0,4]; 95th=3.8; pooled surface mean=4/3.
        a = geometry(r, p, (1, 1, 1))
        self.assertAlmostEqual(a["hd95_mm"], 3.8)
        self.assertAlmostEqual(a["assd_mm"], 4 / 3)

    def test_no_spacing(self):
        a = np.ones((2, 2, 2))
        self.assertEqual(audit_binary(a, a)["surface_status"], "spacing_not_supplied")

    def test_regions_coverage(self):
        r = np.array([1, 1, 2, 2, 4, 0, 0, 0]).reshape(2, 2, 2)
        p = np.array([1, 0, 1, 1, 0, 0, 1, 0]).reshape(r.shape)
        m = {a["label"]: a for a in label_coverage(r, p, [1, 2, 4])}
        self.assertEqual([m[k]["coverage"] for k in [1, 2, 4]], [0.5, 1, 0])

    def test_absent_region(self):
        r = np.zeros((2, 2, 2))
        self.assertIsNone(label_coverage(r, r, [2])[0]["coverage"])

    def test_correct_labels(self):
        r = np.array([1, 2, 0, 0]).reshape(2, 2, 1)
        p = np.array([2, 1, 0, 0]).reshape(r.shape)
        d = {m["region"]: m["dice"] for m in audit_labels(r, p, [1, 2])}
        self.assertEqual(d, {"1": 0.0, "2": 0.0, "foreground_union": 1.0})

    def test_components(self):
        r = np.zeros((5, 5, 5))
        r[0, 0, 0] = 1
        r[4, 4, 3:5] = 1
        p = np.zeros_like(r)
        p[4, 4, 4] = 1
        a = component_recovery(r, p, 0.5)
        self.assertEqual(a["reference_components"], 2)
        self.assertEqual(a["recovered_reference_components"], 1)

    def test_connectivity(self):
        r = np.zeros((3, 3, 3))
        r[0, 0, 0] = r[1, 1, 1] = 1
        self.assertEqual(component_recovery(r, r)["reference_components"], 2)

    def test_threshold_inclusive(self):
        r = np.array([1, 0]).reshape(2, 1, 1)
        p = np.array([0.5, 0.4]).reshape(r.shape)
        rows = threshold_sweep(r, p, [0.5, 0.6])
        self.assertEqual(rows[0]["dice"], 1)
        self.assertEqual(rows[1]["dice"], 0)

    def test_invalid_inputs(self):
        a = np.zeros((2, 2, 2))
        for b in (np.ones((3, 2, 2)), np.full_like(a, np.nan), np.full_like(a, 2)):
            with self.assertRaises(ValueError):
                counts(a, b)
        with self.assertRaises(ValueError):
            geometry(a, a, (0, 1, 1))
        with self.assertRaises(ValueError):
            threshold_sweep(a, np.full_like(a, 1.1), [0.5])
        with self.assertRaises(ValueError):
            label_coverage(np.full_like(a, 3), a, [1, 2])
        for args in [(-1, 1, 2, 3), (1.5, 1, 2, 3), (0, 0, 0, 0)]:
            with self.assertRaises(ValueError):
                Counts(*args)

    def test_symmetry(self):
        rng = np.random.default_rng(1)
        r = rng.random((5, 5, 5)) > 0.65
        p = rng.random((5, 5, 5)) > 0.65
        a = geometry(r, p, (1, 2, 3))
        b = geometry(p, r, (1, 2, 3))
        self.assertAlmostEqual(a["hd95_mm"], b["hd95_mm"])
        self.assertAlmostEqual(a["assd_mm"], b["assd_mm"])


class StatsTests(unittest.TestCase):
    def test_bootstrap_reproducible(self):
        a = summarize([0.1, 0.4, 0.7, None], n_resamples=1000)
        b = summarize([0.1, 0.4, 0.7, None], n_resamples=1000)
        self.assertEqual(a, b)
        self.assertEqual(a["n_defined"], 3)
        self.assertAlmostEqual(a["mean"], 0.4)

    def test_empty_singleton(self):
        self.assertIsNone(summarize([None])["mean"])
        self.assertIsNone(summarize([0.2])["ci_low"])

    def test_paired(self):
        a = paired_difference(
            {"a": 0.8, "b": None, "c": 0.5},
            {"b": 0.2, "c": 0.3, "a": 0.4},
            n_resamples=100,
        )
        self.assertAlmostEqual(a["mean"], 0.3)
        self.assertEqual(a["n_defined"], 2)
        with self.assertRaises(ValueError):
            paired_difference({"a": 1}, {"b": 1})

    def test_macro_pooled_difference(self):
        from segaudit3d.metrics import binary_metrics

        a = Counts(1, 5, 0, 0)
        b = Counts(0, 5, 0, 4)
        rows = [
            {
                "case_id": str(i),
                **{k: getattr(c, k) for k in ["tp", "tn", "fp", "fn"]},
                **binary_metrics(c),
            }
            for i, c in enumerate((a, b))
        ]
        r = summarize_binary(rows, n_resamples=100)
        self.assertEqual(r["case_macro"]["dice"]["mean"], 0.5)
        self.assertAlmostEqual(r["pooled_voxel_metrics"]["dice"], 1 / 3)

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            summarize([np.nan])
        with self.assertRaises(ValueError):
            summarize([1], n_resamples=0)


if __name__ == "__main__":
    unittest.main()
