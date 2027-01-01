![SegAudit3D — Volumetric segmentation evaluation and failure auditing](https://raw.githubusercontent.com/MedRahmouni/SegAudit3D/main/docs/assets/banner.svg)

# SegAudit3D

[![PyPI version](https://img.shields.io/pypi/v/segaudit3d.svg)](https://pypi.org/project/segaudit3d/)
[![Zenodo DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25884299.svg)](https://doi.org/10.5281/zenodo.25884299)

**Did the model miss a small object or shift the entire mask?** SegAudit3D evaluates aligned 3D masks with overlap scores, physical surface distances, component recovery and case-level uncertainty. Use it from Python or the command line for research.

**Version 1.0.1** | [Documentation](https://medrahmouni.github.io/SegAudit3D/) | [Release notes](https://github.com/MedRahmouni/SegAudit3D/blob/main/CHANGELOG.md) | [Notebook](https://github.com/MedRahmouni/SegAudit3D/blob/main/Quickstart.ipynb)

[Install](https://medrahmouni.github.io/SegAudit3D/install.html) · [Examples](https://medrahmouni.github.io/SegAudit3D/examples.html) · [CLI and reports](https://medrahmouni.github.io/SegAudit3D/cli.html) · [API](https://medrahmouni.github.io/SegAudit3D/api.html) · [Metrics](https://medrahmouni.github.io/SegAudit3D/math.html) · [FAQ](https://medrahmouni.github.io/SegAudit3D/faq.html)

## What does a one-voxel shift cost?

![Two central slices each have two missed, two shared and two extra voxels](https://raw.githubusercontent.com/MedRahmouni/SegAudit3D/main/docs/assets/shift.svg)

A 2 × 2 × 2 cube moves one voxel along the first axis. The figure shows one of two identical occupied slices. The other two slices contain only background. Each mask has eight foreground voxels and they share four. Dice is 8/16 and IoU is 4/12.

## Installation

Use Python 3.10 or later in a fresh virtual environment. The core package installs NumPy and SciPy. Add the NIfTI extra for NiBabel.

```sh
python -m pip install "segaudit3d[nifti]==1.0.1"
segaudit3d --help
```

For NumPy arrays alone, use `python -m pip install segaudit3d`.

## Python example

    from segaudit3d import audit_binary, summarize_binary
    import numpy as np
    reference = np.zeros((4,4,4), dtype=bool)
    reference[1:3,1:3,1:3] = True
    prediction = np.roll(reference, 1, axis=0)
    row = audit_binary(reference, prediction, spacing=(1,1,2), components=True)
    report = summarize_binary([dict(case_id="local-001", **row)])

    assert row["dice"] == 0.5
    assert row["hd95_mm"] == 1
    assert row["assd_mm"] == 0.5

## Change the axis

Replace `axis=0` with `axis=2` and rerun the audit. The third axis has 2 mm spacing. Dice stays at 0.50 while HD95 doubles to 2 mm and ASSD doubles to 1 mm. Overlap alone cannot distinguish these displacements.

![Evaluation workflow](https://raw.githubusercontent.com/MedRahmouni/SegAudit3D/main/docs/assets/workflow.svg)

## Run a synthetic audit

From a [source checkout](https://github.com/MedRahmouni/SegAudit3D) run the following commands in a fresh environment.


    python -m pip install .
    python examples/generate_demo.py synthetic_inputs
    segaudit3d synthetic_inputs/manifest.csv --output synthetic_audit --components --n-resamples 1000
    python -m unittest discover -s tests -v

All demo volumes are synthetic. Output folders must not already exist. A CSV input manifest contains case_id, reference, prediction and optional sx_mm, sy_mm, sz_mm (all or none). Relative paths resolve against the manifest folder. Outputs are case_metrics.csv and summary.json, with optional regional_coverage.csv and threshold_sweep.csv. Case IDs are intentionally retained locally; do not distribute identifiable inputs or outputs.

## Choose a mode

- Binary inputs: exact 0/1 reference and prediction.
- Probability inputs: use --mode probability --threshold 0.5 --sweep 0.3 0.5 0.7. Classification uses >= threshold. Select thresholds on a designated development cohort, never on the final evaluation cohort.
- Multiclass inputs: --mode labels --labels 1 2 4; each label plus union is evaluated. Supply all present positive labels; zero means background.
- Regional coverage: --mode coverage --labels 1 2 4; prediction is binary whole foreground, reference has mutually exclusive integer labels. Coverage is TP within that reference region / reference region voxels, which measures recall only.
- NPY arrays require aligned axes/shapes and explicit physical spacing for distances. Optional NIfTI loading: install source with .[nifti]; affines must match after unit conversion, axes must be orthogonal, no implicit resampling or silent geometry inference. 
## Read the output

```csv
case_id,reference,prediction,sx_mm,sy_mm,sz_mm
SYN-0,ref-0.npy,pred-0.npy,1,1,2
```

The first demo pair is identical. Check for Dice 1 and HD95 0 in `case_metrics.csv`. The next two spheres shrink and move sideways. Inspect their signed volume errors before opening `summary.json`. A single average hides which case lost the most foreground.

## Metric conventions

Counts use integer TP/TN/FP/FN. Dice = 2TP/(2TP+FP+FN), IoU = TP/(TP+FP+FN). Precision, sensitivity, specificity, accuracy, balanced accuracy, signed relative volume error and volume ratio are unsmoothed. Undefined denominators are null, including both-empty Dice. Empty surface cases have null physical distances and an explicit status; no distance penalty is invented.

## Surface distances

HD95 is the maximum of directional 95th percentiles of distance between six-connected boundary voxel centers, and ASSD is the mean of pooled directional distances (not area-weighted). Report this convention; other implementations can differ.

## Component recovery

Component recovery is the proportion of six-connected reference components meeting minimum overlap coverage (default 0.1), not one-to-one lesion detection. Low Dice flags are descriptive (default strict <0.60).

## Cohort summaries

Case macro summaries retain counts of defined/undefined observations; sample SD, percentiles and case-resampled percentile confidence intervals with seeded NumPy RNG are reported for defined values. Pooled metrics sum integer confusion counts first. Paired-difference API rejects inconsistent case IDs. Cases, not voxels, are bootstrap units; this does not correct for selection bias or dependence among cases.
## Why the averages differ

Suppose one case has 9 true positives and no errors. A second has one missed voxel and no predicted foreground. Their mean Dice is 0.50. Pooling gives 18/19, about 0.947. The larger foreground dominates the pooled result.

## Citation

Rahmouni-Hassani, M., Ouanan, M., & Aksasse, B. (2027). *SegAudit3D* (version 1.0.1) [Software]. Zenodo. [https://doi.org/10.5281/zenodo.25884299](https://doi.org/10.5281/zenodo.25884299)

[All versions](https://doi.org/10.5281/zenodo.25884298)

## Attribution and scope

Mohammed Rahmouni-Hassani developed and maintains the software under BSD-3-Clause. Cite the source using CITATION.cff. Use the creator list on the archived version when citing the Zenodo research object.

Related research by Mohammed Rahmouni-Hassani, Mohammed Ouanan and Brahim Aksasse, *T1ce-only whole-tumor segmentation with a 3D U-Net on BraTS 2019 and 2020*, Journal of Theoretical and Applied Information Technology, motivated this later toolkit. This package does not reproduce the original training run. No patient data are included.

See API.md for signatures and Quickstart.ipynb for a synthetic walkthrough. Report defects with minimal synthetic inputs, dependency versions and expected results. Keep medical records and private paths out of issue reports.
