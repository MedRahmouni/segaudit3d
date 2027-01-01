"""Batch research audits from a private CSV input manifest."""

import argparse
import csv
import json
import shutil
import tempfile
from pathlib import Path

from .io import load_pair
from .metrics import (
    audit_binary,
    audit_labels,
    label_coverage,
    threshold_probability,
    threshold_sweep,
)
from .statistics import summarize, summarize_binary


def manifest_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or any(None in row for row in rows):
            raise ValueError("Duplicate headers or unexpected columns")
    if not rows or not {"case_id", "reference", "prediction"}.issubset(
        reader.fieldnames or []
    ):
        raise ValueError("Manifest needs case_id,reference,prediction")
    ids = [(r["case_id"] or "").strip() for r in rows]
    if any(not k for k in ids) or len(set(ids)) != len(ids):
        raise ValueError("Empty or duplicate case ID")
    if any(k.startswith(("=", "+", "-", "@")) or "\n" in k or "\r" in k for k in ids):
        raise ValueError("Unsafe spreadsheet case identifier")
    for row, id_ in zip(rows, ids):
        if not row["reference"] or not row["prediction"]:
            raise ValueError("Empty input path")
        row["case_id"] = id_
    return rows


def _spacing_row(r):
    v = [r.get(k, "") or "" for k in ("sx_mm", "sy_mm", "sz_mm")]
    if all(x == "" for x in v):
        return None
    if any(x == "" for x in v):
        raise ValueError("Provide all spacing fields or none")
    return [float(x) for x in v]


def _write_csv(path, rows):
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def run_batch(
    manifest,
    output,
    *,
    mode="binary",
    labels=(),
    threshold=0.5,
    dice_flag=0.6,
    components=False,
    n_resamples=10000,
    seed=42,
    sweep=(),
):
    manifest = Path(manifest).resolve()
    output = Path(output)
    if output.exists():
        raise FileExistsError("Output directory already exists")
    if mode not in ("binary", "probability", "labels", "coverage"):
        raise ValueError("Unknown mode")
    if mode in ("labels", "coverage") and not labels:
        raise ValueError("Specify label set")
    if sweep and mode != "probability":
        raise ValueError("Threshold sweep is only available for probability mode")
    if mode not in ("labels", "coverage") and labels:
        raise ValueError("Labels apply only to label/coverage mode")
    cases = []
    regions = []
    sweeps = []
    for ix, r in enumerate(manifest_rows(manifest), 1):
        # Never emit absolute input paths. Retain case IDs locally for pairing; protect output.
        try:
            a, b, s = load_pair(
                manifest.parent / r["reference"],
                manifest.parent / r["prediction"],
                _spacing_row(r),
            )
            kw = {"dice_flag": dice_flag, "components": components}
            if mode == "labels":
                rr = audit_labels(a, b, labels, s, **kw)
            elif mode == "coverage":
                cov = label_coverage(a, b, labels)
                regions.extend({"case_id": r["case_id"], **c} for c in cov)
                rr = [{"region": "foreground_union", **audit_binary(a > 0, b, s, **kw)}]
            else:
                if mode == "probability":
                    if sweep:
                        sweeps.extend(
                            {"case_id": r["case_id"], **d}
                            for d in threshold_sweep(a, b, sweep)
                        )
                    b = threshold_probability(b, threshold)
                rr = [{"region": "foreground", **audit_binary(a, b, s, **kw)}]
            cases.extend({"case_id": r["case_id"], **d} for d in rr)
        except (ValueError, OSError, RuntimeError) as e:
            raise ValueError(f"Manifest row {ix}: {type(e).__name__}: {e}") from e
    summary = {
        "mode": mode,
        "threshold": threshold if mode == "probability" else None,
        "dice_flag": dice_flag,
        "bootstrap_seed": seed,
        "n_resamples": n_resamples,
        "regions": {
            k: summarize_binary(
                [r for r in cases if r["region"] == k],
                n_resamples=n_resamples,
                seed=seed,
            )
            for k in dict.fromkeys(r["region"] for r in cases)
        },
        "warning": "Case IDs are retained for authorized local review. Descriptive research audit; no clinical decision.",
    }
    if regions:
        summary["coverage"] = {
            str(k): summarize(
                [r["coverage"] for r in regions if r["label"] == k],
                n_resamples=n_resamples,
                seed=seed,
            )
            for k in labels
        }
    if sweeps:
        summary["exploratory_threshold_sweep"] = {
            str(t): summarize_binary(
                [r for r in sweeps if r["threshold"] == t],
                n_resamples=n_resamples,
                seed=seed,
            )
            for t in sweep
        }
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=".segaudit-", dir=output.parent))
    try:
        _write_csv(temp / "case_metrics.csv", cases)
        if regions:
            _write_csv(temp / "regional_coverage.csv", regions)
        if sweeps:
            _write_csv(temp / "threshold_sweep.csv", sweeps)
        (temp / "summary.json").write_text(
            json.dumps(summary, allow_nan=False, indent=2) + "\n", encoding="utf-8"
        )
        if output.exists():
            raise FileExistsError("Output directory appeared")
        temp.rename(output)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument(
        "--mode",
        choices=["binary", "probability", "labels", "coverage"],
        default="binary",
    )
    p.add_argument("--labels", nargs="+", type=int, default=[])
    p.add_argument("--threshold", type=float, default=0.5)
    p.add_argument("--dice-flag", type=float, default=0.6)
    p.add_argument("--components", action="store_true")
    p.add_argument("--sweep", nargs="+", type=float, default=[])
    p.add_argument("--n-resamples", type=int, default=10000)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args(argv)
    try:
        run_batch(
            a.manifest,
            a.output,
            mode=a.mode,
            labels=a.labels,
            threshold=a.threshold,
            dice_flag=a.dice_flag,
            components=a.components,
            sweep=a.sweep,
            n_resamples=a.n_resamples,
            seed=a.seed,
        )
    except (ValueError, OSError, RuntimeError) as e:
        p.exit(2, f"Error: {e}\n")


if __name__ == "__main__":
    main()
