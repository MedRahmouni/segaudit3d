# Metric conventions

Counts use integer TP/TN/FP/FN. Dice = 2TP/(2TP+FP+FN), IoU = TP/(TP+FP+FN). Precision, sensitivity, specificity, accuracy, balanced accuracy, signed relative volume error and volume ratio are unsmoothed. Undefined denominators are null, including both-empty Dice. Empty surface cases have null physical distances and an explicit status; no distance penalty is invented.

## Surface distances

HD95 is the maximum of directional 95th percentiles of distance between six-connected boundary voxel centers, and ASSD is the mean of pooled directional distances (not area-weighted). Report this convention; other implementations can differ.

## Component recovery

Component recovery is the proportion of six-connected reference components meeting minimum overlap coverage (default 0.1), not one-to-one lesion detection. Low Dice flags are descriptive (default strict <0.60).

## Cohort summaries

Case macro summaries retain counts of defined/undefined observations; sample SD, percentiles and case-resampled percentile confidence intervals with seeded NumPy RNG are reported for defined values. Pooled metrics sum integer confusion counts first. Paired-difference API rejects inconsistent case IDs. Cases, not voxels, are bootstrap units; this does not correct for selection bias or dependence among cases.
## Why the averages differ

Suppose one case has 9 true positives and no errors. A second has one missed voxel and no predicted foreground. Their mean Dice is 0.50. Pooling gives 18/19, about 0.947. The larger foreground dominates the pooled result.
