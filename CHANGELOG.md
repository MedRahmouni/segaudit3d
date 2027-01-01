# Changes for 1.0.1

New illustrated README, worked examples, CLI guide, metric conventions and linked API reference. Scoring and runtime dependencies are unchanged.

# Changes for 1.0.0

- Recalculate row metrics from integer counts before computing case averages. Counts take priority over supplied ratios.
- Validate seeds even for empty samples and convert NumPy integer controls for JSON.
- Reject ambiguous CSV headers, excess cells and formula-like case IDs.
- Add exhaustive 2 × 2 × 1 confusion-count checks and regression tests.
- Reformat Python sources, separate archive credit from package maintenance and remove private study review files.
