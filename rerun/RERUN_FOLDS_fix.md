# Leave-one-out folds (End-of-Summer, test IoU, pooled)


## LOGO

| fold | NIR | SNOMAP | KMeans | SVM | RandomForest | GradientBoosting | UNet_orig | best |
|---|---|---|---|---|---|---|---|---|
| LOGO-Nigardsbreen | 0.9005 | 0.8984 | 0.9020 | 0.8892 | 0.9025 | 0.8962 | 0.9444 | UNet_orig |
| LOGO-Tunsbergdalsbreen | 0.8919 | 0.8922 | 0.8804 | 0.9048 | 0.9055 | 0.9026 | 0.9525 | UNet_orig |
| LOGO-Austerdalsbreen | 0.9124 | 0.9120 | 0.9062 | 0.9256 | 0.9220 | 0.9221 | 0.9610 | UNet_orig |
| LOGO-Austdalsbreen | 0.9099 | 0.9108 | 0.9047 | 0.9148 | 0.9065 | 0.9071 | 0.9669 | UNet_orig |
| LOGO-Holaabreen | 0.7041 | 0.7308 | 0.7202 | 0.7358 | 0.7012 | 0.7369 | 0.8117 | UNet_orig |
| LOGO-Jotunheimen-small | 0.6140 | 0.6168 | 0.6091 | 0.6329 | 0.6179 | 0.6175 | 0.7876 | UNet_orig |
| **mean** | 0.8221 | 0.8268 | 0.8204 | 0.8338 | 0.8259 | 0.8304 | 0.9040 | |
| **min** | 0.6140 | 0.6168 | 0.6091 | 0.6329 | 0.6179 | 0.6175 | 0.7876 | |
| **max** | 0.9124 | 0.9120 | 0.9062 | 0.9256 | 0.9220 | 0.9221 | 0.9669 | |

U-Net best in 6/6 folds; margin over best other method: mean +6.8, min +3.5, max +15.5 IoU points.

## LOYO

| fold | NIR | SNOMAP | KMeans | SVM | RandomForest | GradientBoosting | UNet_orig | best |
|---|---|---|---|---|---|---|---|---|
| LOYO-2017 | 0.8985 | 0.8986 | 0.9032 | 0.9095 | 0.7853 | 0.8726 | 0.9584 | UNet_orig |
| LOYO-2018 | 0.9245 | 0.9255 | 0.9230 | 0.9303 | 0.6976 | 0.8108 | 0.9587 | UNet_orig |
| LOYO-2019 | 0.8444 | 0.8530 | 0.8506 | 0.8571 | 0.8594 | 0.8585 | 0.9172 | UNet_orig |
| LOYO-2020 | 0.8726 | 0.8730 | 0.8664 | 0.8638 | 0.8642 | 0.8659 | 0.9270 | UNet_orig |
| LOYO-2021 | 0.8486 | 0.8346 | 0.8355 | 0.8366 | 0.7760 | 0.7948 | 0.9148 | UNet_orig |
| LOYO-2022 | 0.8765 | 0.8770 | 0.8760 | 0.8816 | 0.8895 | 0.8852 | 0.9611 | UNet_orig |
| **mean** | 0.8775 | 0.8770 | 0.8758 | 0.8798 | 0.8120 | 0.8480 | 0.9395 | |
| **min** | 0.8444 | 0.8346 | 0.8355 | 0.8366 | 0.6976 | 0.7948 | 0.9148 | |
| **max** | 0.9245 | 0.9255 | 0.9230 | 0.9303 | 0.8895 | 0.8852 | 0.9611 | |

U-Net best in 6/6 folds; margin over best other method: mean +5.4, min +2.8, max +7.2 IoU points.
