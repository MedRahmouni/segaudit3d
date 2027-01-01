# SegAudit3D

Evaluate aligned 3D masks with explicit empty-mask handling, physical surface distances, component recovery, region coverage, threshold sweeps and case-level uncertainty. Includes a Python API, command-line interface and synthetic examples for research.

[Documentation](https://medrahmouni.github.io/segaudit3d/) · [PyPI](https://pypi.org/project/segaudit3d/1.0.0/) · [Release notes](https://github.com/MedRahmouni/segaudit3d/releases/tag/v1.0.0)

## Install from PyPI

```sh
python -m pip install "segaudit3d[nifti]==1.0.0"
segaudit3d --help
```

Omit `[nifti]` for NumPy-only inputs.

## Quick start from source
Python 3.10+, NumPy and SciPy. From the source root run the following commands in a new virtual environment.
    
    python -m pip install .
    python examples/generate_demo.py synthetic_inputs
    segaudit3d synthetic_inputs/manifest.csv --output synthetic_audit --components --n-resamples 1000
    python -m unittest discover -s tests -v

All demo volumes are synthetic. Output folders must not already exist. A CSV input manifest contains case_id, reference, prediction and optional sx_mm, sy_mm, sz_mm (all or none). Relative paths resolve against the manifest folder. Outputs are case_metrics.csv and summary.json, with optional regional_coverage.csv and threshold_sweep.csv. Case IDs are intentionally retained locally; do not distribute identifiable inputs or outputs.

- Binary inputs: exact 0/1 reference and prediction.
- Probability inputs: use --mode probability --threshold 0.5 --sweep 0.3 0.5 0.7. Classification uses >= threshold. Select thresholds on a designated development cohort, never on the final evaluation cohort.
- Multiclass inputs: --mode labels --labels 1 2 4; each label plus union is evaluated. Supply all present positive labels; zero means background.
- Regional coverage: --mode coverage --labels 1 2 4; prediction is binary whole foreground, reference has mutually exclusive integer labels. Coverage is TP within that reference region / reference region voxels, not regional Dice.
- NPY arrays require aligned axes/shapes and explicit physical spacing for distances. Optional NIfTI loading: install source with .[nifti]; affines must match after unit conversion, axes must be orthogonal, no implicit resampling or silent geometry inference. 

## Definitions and reporting
Counts use integer TP/TN/FP/FN. Dice = 2TP/(2TP+FP+FN), IoU = TP/(TP+FP+FN). Precision, sensitivity, specificity, accuracy, balanced accuracy, signed relative volume error and volume ratio are unsmoothed. Undefined denominators are null, including both-empty Dice. Empty surface cases have null physical distances and an explicit status; no distance penalty is invented. HD95 is the maximum of directional 95th percentiles of distance between six-connected boundary voxel centers, and ASSD is the mean of pooled directional distances (not area-weighted). Report this convention; other implementations can differ. Component recovery is the proportion of six-connected reference components meeting minimum overlap coverage (default 0.1), not one-to-one lesion detection. Low Dice flags are descriptive (default strict <0.60).

Case macro summaries retain counts of defined/undefined observations; sample SD, percentiles and case-resampled percentile confidence intervals with seeded NumPy RNG are reported for defined values. Pooled metrics sum integer confusion counts first. Paired-difference API rejects inconsistent case IDs. Cases, not voxels, are bootstrap units; this does not correct for selection bias or dependence among cases.

## Python API

    from segaudit3d import audit_binary, summarize_binary
    import numpy as np
    reference = np.zeros((4,4,4), dtype=bool)
    reference[1:3,1:3,1:3] = True
    prediction = np.roll(reference, 1, axis=0)
    row = audit_binary(reference, prediction, spacing=(1,1,2), components=True)
    report = summarize_binary([dict(case_id="local-001", **row)])

    assert row["dice"] == 0.5

Use matching grids, label semantics and spacing established independently. This is a technical assessment tool, not a clinical device, diagnostic tool, or evidence of clinical readiness.

## Attribution and scope

Mohammed Rahmouni-Hassani developed and maintains the software under BSD-3-Clause. Cite the source using CITATION.cff. Use the creator list on the archived version when citing the Zenodo research object.

Related research by Mohammed Rahmouni-Hassani, Mohammed Ouanan and Brahim Aksasse, *T1ce-only whole-tumor segmentation with a 3D U-Net on BraTS 2019 and 2020*, Journal of Theoretical and Applied Information Technology, motivated this later toolkit. This package does not reproduce the original training run. No patient data are included.

See API.md for signatures and Quickstart.ipynb for a synthetic walkthrough. Report defects with minimal synthetic inputs, dependency versions and expected results. Keep medical records and private paths out of issue reports.
