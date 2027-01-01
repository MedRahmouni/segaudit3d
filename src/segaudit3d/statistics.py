"""Case-level aggregation. Bootstrap cases (not voxels) and preserve undefined denominators."""

import numpy as np

from .metrics import Counts, binary_metrics


def _controls(n_resamples, confidence):
    if (
        isinstance(n_resamples, bool)
        or not isinstance(n_resamples, (int, np.integer))
        or not 1 <= n_resamples <= 100000
    ):
        raise ValueError("n_resamples must be an integer in [1,100000]")
    if not 0 < float(confidence) < 1:
        raise ValueError("Confidence must lie in (0,1)")


def summarize(values, *, n_resamples=10000, seed=42, confidence=0.95):
    _controls(n_resamples, confidence)
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)) or seed < 0:
        raise ValueError("Use a nonnegative integer seed")
    seed, n_resamples, confidence = int(seed), int(n_resamples), float(confidence)
    vals = list(values)
    a = np.array([float(x) for x in vals if x is not None], dtype=float)
    if not np.isfinite(a).all():
        raise ValueError(
            "Use None for undefined observations; nonfinite values rejected"
        )
    n = len(a)
    out = {
        "n_total": len(vals),
        "n_defined": n,
        "n_undefined": len(vals) - n,
        "mean": None,
        "median": None,
        "sample_sd": None,
        "q1": None,
        "q3": None,
        "ci_low": None,
        "ci_high": None,
        "confidence": float(confidence),
        "n_resamples": n_resamples,
        "seed": seed,
    }
    if not n:
        return out
    out.update(
        mean=float(a.mean()),
        median=float(np.median(a)),
        q1=float(np.quantile(a, 0.25)),
        q3=float(np.quantile(a, 0.75)),
    )
    if n < 2:
        return out
    out["sample_sd"] = float(a.std(ddof=1))
    rng = np.random.default_rng(seed)
    means = []
    # Limit transient index memory. Chunked draws preserve the seeded stream.
    chunk = max(1, min(1000, 1000000 // n))
    for i in range(0, n_resamples, chunk):
        m = min(chunk, n_resamples - i)
        means.extend(a[rng.integers(0, n, size=(m, n))].mean(axis=1))
    lo, hi = np.quantile(means, [(1 - confidence) / 2, (1 + confidence) / 2])
    out.update(ci_low=float(lo), ci_high=float(hi))
    return out


def paired_difference(first, second, **kw):
    """Inputs are mappings keyed by exactly the same case IDs. Complete-pair analysis."""
    if set(first) != set(second):
        raise ValueError("Pair IDs must match exactly; no implicit intersection")
    ids = list(first)  # caller-specified order is part of deterministic replay
    result = summarize(
        [
            None
            if first[k] is None or second[k] is None
            else float(first[k]) - float(second[k])
            for k in ids
        ],
        **kw,
    )
    result["direction"] = "first_minus_second"
    return result


def summarize_binary(rows, *, n_resamples=10000, seed=42):
    rows = list(rows)
    if not rows:
        raise ValueError("At least one case is required")
    if len({r["case_id"] for r in rows}) != len(rows):
        raise ValueError("Expected unique case IDs within region")
    validated = [Counts(*(r[k] for k in ("tp", "tn", "fp", "fn"))) for r in rows]
    rows = [{**r, **binary_metrics(c)} for r, c in zip(rows, validated)]
    pool = Counts(
        *(sum(getattr(c, k) for c in validated) for k in ("tp", "tn", "fp", "fn"))
    )
    fields = (
        "dice",
        "iou",
        "precision",
        "recall",
        "specificity",
        "accuracy",
        "volume_ratio",
        "signed_relative_volume_error",
        "hd95_mm",
        "assd_mm",
    )
    return {
        "n_cases": len(rows),
        "pooled_counts": {k: getattr(pool, k) for k in ("tp", "tn", "fp", "fn")},
        "pooled_voxel_metrics": binary_metrics(pool),
        "case_macro": {
            k: summarize([r.get(k) for r in rows], n_resamples=n_resamples, seed=seed)
            for k in fields
        },
        "low_dice_flags": sum(r.get("low_dice_flag") is True for r in rows)
        if all("low_dice_flag" in r for r in rows)
        else None,
        "undefined_dice": sum(r.get("dice") is None for r in rows),
    }
