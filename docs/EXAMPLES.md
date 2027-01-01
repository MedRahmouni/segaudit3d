# What does a one-voxel shift cost?

![Two central slices each have two missed, two shared and two extra voxels](assets/shift.svg)

A 2 × 2 × 2 cube moves one voxel along the first axis. The figure shows one of two identical occupied slices. The other two slices contain only background. Each mask has eight foreground voxels and they share four. Dice is 8/16 and IoU is 4/12.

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
