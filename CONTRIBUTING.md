# Reproducing an issue
Use a temporary environment and install with python -m pip install ".[nifti]". Run python -m unittest discover -s tests -v. Include a synthetic failure, expected values, spacing, units, software versions and metric convention. Discuss API changes before implementation. Never upload real patient data.
