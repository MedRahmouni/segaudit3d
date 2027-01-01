"""Research-only volumetric segmentation auditing."""

from .metrics import (
    Counts,
    audit_binary,
    audit_labels,
    binary_metrics,
    counts,
    label_coverage,
    threshold_sweep,
)
from .statistics import paired_difference, summarize, summarize_binary

__version__ = "1.0.1"
__all__ = [
    "Counts",
    "audit_binary",
    "audit_labels",
    "binary_metrics",
    "counts",
    "label_coverage",
    "paired_difference",
    "summarize",
    "summarize_binary",
    "threshold_sweep",
]
