import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.spatial.distance import cdist

from segaudit3d.io import load_pair
from segaudit3d.metrics import geometry


class Physical(unittest.TestCase):
    def test_distances(self):
        rng = np.random.default_rng(192)
        for _ in range(20):
            a, b = [rng.random((6, 5, 4)) < 0.14 for j in range(2)]
            s = np.array([0.8, 1.7, 3.0])

            def surface(x, s=s):
                z = np.pad(x, 1)
                return (
                    np.array(
                        [
                            p
                            for p in np.argwhere(x)
                            if any(
                                not z[tuple(p + 1 + v)]
                                for v in np.vstack(
                                    [np.eye(3, dtype=int), -np.eye(3, dtype=int)]
                                )
                            )
                        ]
                    )
                    * s
                )

            m = cdist(surface(a), surface(b))
            d = [m.min(axis=j) for j in (0, 1)]
            g = geometry(a, b, s)
            self.assertAlmostEqual(g["hd95_mm"], max(np.percentile(x, 95) for x in d))
            self.assertAlmostEqual(g["assd_mm"], np.concatenate(d).mean())

    @unittest.skipUnless(
        __import__("importlib.util", fromlist=["find_spec"]).find_spec("nibabel"),
        "Install nifti extra",
    )
    def test_nifti(self):
        import nibabel as nib

        with tempfile.TemporaryDirectory() as t:
            a, b = [Path(t) / (x + ".nii.gz") for x in "ab"]

            def save(p, u, n):
                im = nib.Nifti1Image(
                    np.ones((3, 3, 3), np.uint8), np.diag([n, n, n, 1])
                )
                im.header.set_xyzt_units(u)
                nib.save(im, p)

            save(a, "mm", 1)
            save(b, "meter", 0.001)
            np.testing.assert_allclose(load_pair(a, b)[2], [1] * 3)
            save(b, "mm", 2)
            with self.assertRaises(ValueError):
                load_pair(a, b)
