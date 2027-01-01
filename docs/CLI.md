# Run a synthetic audit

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
