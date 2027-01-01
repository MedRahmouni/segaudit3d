"""Explicit metric conventions; no epsilon smoothing or silent empty-mask substitutions."""

from dataclasses import asdict, dataclass
from numbers import Integral

import numpy as np
from scipy import ndimage as ndi


@dataclass(frozen=True)
class Counts:
    tp: int
    tn: int
    fp: int
    fn: int

    def __post_init__(self):
        for name in ("tp", "tn", "fp", "fn"):
            x = getattr(self, name)
            if isinstance(x, (bool, np.bool_)) or not isinstance(x, Integral) or x < 0:
                raise ValueError("Confusion counts must be nonnegative integers")
            object.__setattr__(self, name, int(x))
        if not self.total:
            raise ValueError("A grid must contain at least one voxel")

    @property
    def total(self):
        return self.tp + self.tn + self.fp + self.fn


def _array(a):
    a = np.asarray(a)
    if (
        a.ndim != 3
        or 0 in a.shape
        or a.dtype.kind not in "buif"
        or not np.isfinite(a).all()
    ):
        raise ValueError("Expected a nonempty finite numeric 3-D array")
    return a


def _pair(a, b):
    a, b = _array(a), _array(b)
    if a.shape != b.shape:
        raise ValueError("Grid shapes differ; no implicit resampling")
    return a, b


def _binary(a):
    a = _array(a)
    if not np.isin(a, [0, 1]).all():
        raise ValueError("Expected binary values 0/1")
    return a.astype(bool, copy=False)


def _labels(a, labels):
    a = _array(a)
    if (
        not labels
        or len(set(labels)) != len(labels)
        or any(
            not isinstance(k, Integral) or isinstance(k, (bool, np.bool_)) or k <= 0
            for k in labels
        )
    ):
        raise ValueError("Specify distinct positive integer labels")
    if not np.isin(a, [0, *labels]).all():
        raise ValueError("Unexpected label; provide every permitted foreground label")
    return a


def _spacing(spacing):
    v = np.asarray(spacing, dtype=float)
    if v.shape != (3,) or not np.isfinite(v).all() or (v <= 0).any():
        raise ValueError("Spacing must be three positive finite values in mm")
    return tuple(float(x) for x in v)


def _prob(a):
    a = _array(a)
    if a.min() < 0 or a.max() > 1:
        raise ValueError("Probabilities must lie in [0,1]")
    return a


def _threshold(t):
    t = float(t)
    if not np.isfinite(t) or not 0 <= t <= 1:
        raise ValueError("Threshold must lie in [0,1]")
    return t


def counts(reference, prediction):
    r, p = _pair(reference, prediction)
    r, p = _binary(r), _binary(p)
    tp = int(np.count_nonzero(r & p))
    rp = int(np.count_nonzero(r))
    pp = int(np.count_nonzero(p))
    return Counts(tp, int(r.size - rp - pp + tp), pp - tp, rp - tp)


def _ratio(n, d):
    return n / d if d else None


def binary_metrics(c):
    """None means undefined; both-empty Dice/IoU are undefined, not a perfect score."""
    t, n, p, f = c.tp, c.tn, c.fp, c.fn
    return {
        "dice": _ratio(2 * t, 2 * t + p + f),
        "iou": _ratio(t, t + p + f),
        "precision": _ratio(t, t + p),
        "recall": _ratio(t, t + f),
        "specificity": _ratio(n, n + p),
        "accuracy": (t + n) / c.total,
        "foreground_fraction": (t + f) / c.total,
        "predicted_fraction": (t + p) / c.total,
        "volume_ratio": _ratio(t + p, t + f),
        "signed_relative_volume_error": _ratio(p - f, t + f),
        "false_negative_fraction_of_error": _ratio(f, p + f),
        "balanced_accuracy": (
            (t / (t + f) + n / (n + p)) / 2 if t + f and n + p else None
        ),
    }


def geometry(reference, prediction, spacing):
    """Six-connected surface voxels, max of directed 95th percentiles, pooled mean surface distance."""
    r, p = _pair(reference, prediction)
    r, p = _binary(r), _binary(p)
    s = _spacing(spacing)
    if not r.any() or not p.any():
        return {
            "hd95_mm": None,
            "assd_mm": None,
            "surface_status": "empty_reference_and_prediction"
            if not r.any() and not p.any()
            else ("empty_reference" if not r.any() else "empty_prediction"),
        }
    st = ndi.generate_binary_structure(3, 1)
    rs = r & ~ndi.binary_erosion(r, structure=st, border_value=0)
    ps = p & ~ndi.binary_erosion(p, structure=st, border_value=0)
    rp = ndi.distance_transform_edt(~ps, sampling=s)[rs]
    pr = ndi.distance_transform_edt(~rs, sampling=s)[ps]
    return {
        "hd95_mm": float(max(np.percentile(rp, 95), np.percentile(pr, 95))),
        "assd_mm": float((rp.sum() + pr.sum()) / (len(rp) + len(pr))),
        "surface_status": "defined",
    }


def component_recovery(reference, prediction, min_coverage=0.1):
    """Reference connected-component coverage screen; NOT a one-to-one lesion detector."""
    r, p = _pair(reference, prediction)
    r, p = _binary(r), _binary(p)
    x = float(min_coverage)
    if not np.isfinite(x) or not 0 < x <= 1:
        raise ValueError("Component minimum coverage must be in (0,1]")
    comp, n = ndi.label(r, structure=ndi.generate_binary_structure(3, 1))
    pred_comp, npred = ndi.label(p, structure=ndi.generate_binary_structure(3, 1))
    del pred_comp
    sizes = np.bincount(comp.ravel(), minlength=n + 1)[1:]
    hit = np.bincount(comp[p], minlength=n + 1)[1:]
    recovered = int(np.count_nonzero(hit / sizes >= x)) if n else 0
    return {
        "reference_components": int(n),
        "prediction_components": int(npred),
        "recovered_reference_components": recovered,
        "reference_component_recovery": _ratio(recovered, int(n)),
        "component_min_coverage": x,
    }


def audit_binary(
    reference,
    prediction,
    spacing=None,
    *,
    dice_flag=0.6,
    components=False,
    component_min_coverage=0.1,
):
    r, p = _pair(reference, prediction)
    r, p = _binary(r), _binary(p)
    c = counts(r, p)
    m = binary_metrics(c)
    threshold = _threshold(dice_flag)
    if not c.tp + c.fn and not c.tp + c.fp:
        state = "both_empty"
    elif not c.tp + c.fn:
        state = "reference_empty"
    elif not c.tp + c.fp:
        state = "prediction_empty"
    else:
        state = "both_nonempty"
    result = {
        **asdict(c),
        **m,
        "mask_state": state,
        "dice_flag_threshold": threshold,
        "low_dice_flag": None if m["dice"] is None else m["dice"] < threshold,
    }
    if spacing is None:
        result.update(hd95_mm=None, assd_mm=None, surface_status="spacing_not_supplied")
    else:
        result.update(geometry(r, p, spacing))
    if components:
        result.update(component_recovery(r, p, component_min_coverage))
    return result


def label_coverage(reference_labels, binary_prediction, labels):
    """Fraction of each reference region covered by a binary prediction, not region Dice."""
    labels = tuple(labels)
    r, p = _pair(reference_labels, binary_prediction)
    r, p = _labels(r, labels), _binary(p)
    result = []
    for k in labels:
        region = r == k
        n = int(region.sum())
        h = int(np.count_nonzero(region & p))
        result.append(
            {
                "label": int(k),
                "reference_voxels": n,
                "covered_voxels": h,
                "coverage": _ratio(h, n),
            }
        )
    return result


def audit_labels(reference, prediction, labels, spacing=None, **kw):
    """Mutually exclusive label maps; separate classwise and whole-foreground audits."""
    labels = tuple(labels)
    r, p = _pair(reference, prediction)
    r, p = _labels(r, labels), _labels(p, labels)
    return [
        {"region": str(k), **audit_binary(r == k, p == k, spacing, **kw)}
        for k in labels
    ] + [{"region": "foreground_union", **audit_binary(r > 0, p > 0, spacing, **kw)}]


def threshold_sweep(reference, probability, thresholds):
    """Same-case sweep, no threshold selection policy implied."""
    r, p = _pair(reference, probability)
    r, p = _binary(r), _prob(p)
    ts = [_threshold(t) for t in thresholds]
    if not ts or len(set(ts)) != len(ts):
        raise ValueError("Thresholds must be nonempty and distinct")
    return [
        {"threshold": t, **asdict(c), **binary_metrics(c)}
        for t in ts
        for c in [counts(r, p >= t)]
    ]


def threshold_probability(probability, threshold):
    return _prob(probability) >= _threshold(threshold)
