"""Local volume loading. Explicit mm geometry, no implicit resampling."""

from pathlib import Path

import numpy as np

from .metrics import _array, _spacing


def _nifti(p):
    try:
        import nibabel as nib
    except ImportError as e:
        raise RuntimeError("Install the optional nifti extra") from e
    i = nib.load(str(p))
    a = _array(np.asanyarray(i.dataobj))
    A = np.asarray(i.affine, dtype=float)
    if (
        A.shape != (4, 4)
        or not np.isfinite(A).all()
        or not np.allclose(A[3], [0, 0, 0, 1])
    ):
        raise ValueError("Invalid NIfTI affine")
    unit = i.header.get_xyzt_units()[0]
    scales = {"mm": 1.0, "meter": 1000.0, "micron": 0.001}
    if unit not in scales:
        raise ValueError("NIfTI spatial units must be explicit")
    A = A.copy()
    A[:3, :] *= scales[unit]
    spacing = np.linalg.norm(A[:3, :3], axis=0)
    s = _spacing(spacing)
    direction = A[:3, :3] / spacing
    if not np.allclose(direction.T @ direction, np.eye(3), atol=1e-5, rtol=0):
        raise ValueError("Sheared affines are not supported")
    return a, A, s


def load_pair(reference, prediction, spacing=None):
    a, b = Path(reference), Path(prediction)
    if a.suffix == b.suffix == ".npy":
        r = _array(np.load(a, allow_pickle=False))
        p = _array(np.load(b, allow_pickle=False))
        s = None if spacing is None else _spacing(spacing)
    elif all(x.name.endswith((".nii", ".nii.gz")) for x in (a, b)):
        r, A, s = _nifti(a)
        p, B, _s2 = _nifti(b)
        if not np.allclose(A, B, atol=1e-5, rtol=0):
            raise ValueError("NIfTI affines differ")
        if spacing is not None and not np.allclose(
            _spacing(spacing), s, atol=1e-5, rtol=0
        ):
            raise ValueError("Manual spacing conflicts with NIfTI geometry")
    else:
        raise ValueError("Use two NPY files or two NIfTI files")
    if r.shape != p.shape:
        raise ValueError("Grid shapes differ")
    return r, p, s
