# Installation

Use Python 3.10 or later in a fresh virtual environment. The core package installs NumPy and SciPy. Add the NIfTI extra for NiBabel.

```sh
python -m pip install "segaudit3d[nifti]==1.0.1"
segaudit3d --help
```

For NumPy arrays alone, use `python -m pip install segaudit3d`.

## Offline installation

On a connected machine with the same platform and Python version, run `python -m pip download --only-binary=:all: -d wheelhouse "segaudit3d[nifti]==1.0.1"`. Transfer the directory and run `python -m pip install --no-index --find-links wheelhouse "segaudit3d[nifti]==1.0.1"` from its parent.
