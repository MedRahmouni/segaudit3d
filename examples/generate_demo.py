"""Generate purely synthetic masks and input manifest in a new directory."""

import argparse
from pathlib import Path

import numpy as np

p = argparse.ArgumentParser()
p.add_argument("output", type=Path)
a = p.parse_args()
a.output.mkdir(parents=True)
rows = ["case_id,reference,prediction,sx_mm,sy_mm,sz_mm"]
for j in range(3):
    x, y, z = np.indices((24, 24, 24))
    ref = (x - 12) ** 2 + (y - 12) ** 2 + (z - 12) ** 2 <= 49
    pred = (x - 12 - j) ** 2 + (y - 12) ** 2 + (z - 12) ** 2 <= (7 - j) ** 2
    np.save(a.output / f"ref-{j}.npy", ref.astype(np.uint8))
    np.save(a.output / f"pred-{j}.npy", pred.astype(np.uint8))
    rows.append(f"SYN-{j},ref-{j}.npy,pred-{j}.npy,1,1,2")
(a.output / "manifest.csv").write_text("\n".join(rows) + "\n")
