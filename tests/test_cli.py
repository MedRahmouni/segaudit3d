import tempfile
import unittest
from pathlib import Path

import numpy as np

from segaudit3d.cli import run_batch
from segaudit3d.io import load_pair


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        r = np.zeros((4, 4, 4))
        r[1:3, 1:3, 1:3] = 1
        np.save(self.base / "r.npy", r)
        np.save(self.base / "p.npy", r)
        self.man = self.base / "manifest.csv"
        self.man.write_text(
            "case_id,reference,prediction,sx_mm,sy_mm,sz_mm\nsynthetic-1,r.npy,p.npy,1,1,2\n"
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_binary(self):
        o = self.base / "out"
        res = run_batch(self.man, o, n_resamples=100, components=True)
        self.assertEqual(
            res["regions"]["foreground"]["pooled_voxel_metrics"]["dice"], 1
        )
        self.assertTrue((o / "case_metrics.csv").is_file())
        self.assertNotIn(str(self.base), (o / "summary.json").read_text())
        with self.assertRaises(FileExistsError):
            run_batch(self.man, o)

    def test_coverage(self):
        r = np.load(self.base / "r.npy")
        r[1, 1, 1] = 2
        np.save(self.base / "r.npy", r)
        o = self.base / "out"
        res = run_batch(self.man, o, mode="coverage", labels=[1, 2], n_resamples=100)
        self.assertEqual(res["coverage"]["2"]["mean"], 1)
        self.assertTrue((o / "regional_coverage.csv").is_file())

    def test_probability_sweep(self):
        p = np.load(self.base / "p.npy") * 0.6
        np.save(self.base / "p.npy", p)
        o = self.base / "out"
        res = run_batch(
            self.man, o, mode="probability", sweep=[0.5, 0.7], n_resamples=100
        )
        self.assertEqual(
            res["exploratory_threshold_sweep"]["0.7"]["pooled_voxel_metrics"]["dice"], 0
        )
        self.assertIsNone(res["exploratory_threshold_sweep"]["0.7"]["low_dice_flags"])

    def test_duplicate_ids(self):
        self.man.write_text(self.man.read_text() + "synthetic-1,r.npy,p.npy,1,1,1\n")
        with self.assertRaises(ValueError):
            run_batch(self.man, self.base / "out")
        self.assertFalse((self.base / "out").exists())

    def test_bad_geometry(self):
        np.save(self.base / "p.npy", np.zeros((5, 5, 5)))
        with self.assertRaises(ValueError):
            run_batch(self.man, self.base / "out")
        self.assertFalse((self.base / "out").exists())

    def test_partial_spacing(self):
        self.man.write_text(
            "case_id,reference,prediction,sx_mm,sy_mm\ns,r.npy,p.npy,1,1\n"
        )
        with self.assertRaises(ValueError):
            run_batch(self.man, self.base / "out")

    def test_geometry_without_spacing(self):
        _, _, s = load_pair(self.base / "r.npy", self.base / "p.npy")
        self.assertIsNone(s)


if __name__ == "__main__":
    unittest.main()
