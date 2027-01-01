# Public API
Use aligned finite 3D arrays with matching axes. Supply spacing in millimetres. Undefined ratios return None. See README for examples.

## Counts

    Counts(tp: int, tn: int, fp: int, fn: int) -> None

Counts(tp: int, tn: int, fp: int, fn: int)

## counts

    counts(reference, prediction)

TP, TN, FP and FN.

## binary_metrics

    binary_metrics(c)

None means undefined; both-empty Dice/IoU are undefined, not a perfect score.

## audit_binary

    audit_binary(reference, prediction, spacing=None, *, dice_flag=0.6, components=False, component_min_coverage=0.1)

Binary overlap, optional surface distances and component measures.

## label_coverage

    label_coverage(reference_labels, binary_prediction, labels)

Fraction of each reference region covered by a binary prediction, not region Dice.

## audit_labels

    audit_labels(reference, prediction, labels, spacing=None, **kw)

Mutually exclusive label maps; separate classwise and whole-foreground audits.

## threshold_sweep

    threshold_sweep(reference, probability, thresholds)

Same-case sweep, no threshold selection policy implied.

## summarize

    summarize(values, *, n_resamples=10000, seed=42, confidence=0.95)

Descriptive statistics and percentile interval.

## paired_difference

    paired_difference(first, second, **kw)

Inputs are mappings keyed by exactly the same case IDs. Complete-pair analysis.

## summarize_binary

    summarize_binary(rows, *, n_resamples=10000, seed=42)

Case and pooled metrics.
