import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from segaudit3d import counts, summarize, summarize_binary
from segaudit3d.cli import manifest_rows


class Regression(unittest.TestCase):
    def test_counts_only(self):
        r = summarize_binary([{"case_id": "a", "tp": 1, "tn": 5, "fp": 0, "fn": 2}])
        self.assertEqual(r["case_macro"]["dice"]["mean"], 0.5)
        self.assertEqual(r["undefined_dice"], 0)

    def test_seed(self):
        with self.assertRaises(ValueError):
            summarize([], seed=-1)
        json.dumps(summarize([1, 2], seed=np.int64(4), n_resamples=np.int32(50)))

    def test_manifest(self):
        with TemporaryDirectory() as t:
            p = Path(t) / "manifest.csv"
            for data in [
                "case_id,reference,prediction\n=1,a,b",
                "case_id,reference,prediction,prediction\nx,a,b,c",
                "case_id,reference,prediction\nx,a,b,c",
            ]:
                p.write_text(data)
                with self.assertRaises(ValueError):
                    manifest_rows(p)

    def test_enumeration(self):
        for a in range(16):
            for b in range(16):
                r, p = [
                    np.array(list(map(int, format(x, "04b")))).reshape(2, 2, 1)
                    for x in (a, b)
                ]
                c = counts(r, p)
                self.assertEqual(
                    (c.tp, c.tn, c.fp, c.fn),
                    tuple(
                        int(x).bit_count()
                        for x in (a & b, 15 ^ (a | b), b & ~a, a & ~b)
                    ),
                )
