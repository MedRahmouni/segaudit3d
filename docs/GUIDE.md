# Where did the segmentation fail?

![Check grids, audit each case and compare summaries](assets/workflow.svg)

Start with the [shifted cube](EXAMPLES.md) to see why two predictions with equal Dice can have different surface errors. Then [install the package](INSTALL.md) and [run three synthetic cases](CLI.md).

## Choose a question

| Question | Inspect | Watch for |
|---|---|---|
| Did the mask miss foreground? | Sensitivity and false negatives | Large background counts can hide misses in accuracy. |
| Did the boundary move? | HD95 and ASSD in mm | Check spacing and empty surfaces first. |
| Did a small object disappear? | Component recovery | A large object can dominate Dice. |
| Did the model swap classes? | Per-label Dice and foreground union | A perfect union can hide a label swap. |

## Report a reproducible result

Record package version, grid preparation, label definitions, probability cutoff, component criterion and surface convention. Include the number of defined cases, aggregation method, bootstrap seed and resample count. Keep identifiable case IDs local.

## Citation

Rahmouni-Hassani, M., Ouanan, M., & Aksasse, B. (2027). *SegAudit3D* (version 1.0.1) [Software]. Zenodo. [https://doi.org/10.5281/zenodo.25884299](https://doi.org/10.5281/zenodo.25884299)

[All versions](https://doi.org/10.5281/zenodo.25884298)

## Attribution and scope

Mohammed Rahmouni-Hassani developed and maintains the software under BSD-3-Clause. Cite the source using CITATION.cff. Use the creator list on the archived version when citing the Zenodo research object.

Related research by Mohammed Rahmouni-Hassani, Mohammed Ouanan and Brahim Aksasse, *T1ce-only whole-tumor segmentation with a 3D U-Net on BraTS 2019 and 2020*, Journal of Theoretical and Applied Information Technology, motivated this later toolkit. This package does not reproduce the original training run. No patient data are included.

See API.md for signatures and Quickstart.ipynb for a synthetic walkthrough. Report defects with minimal synthetic inputs, dependency versions and expected results. Keep medical records and private paths out of issue reports.
