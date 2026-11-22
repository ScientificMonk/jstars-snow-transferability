# Re-scoring with one tile image per glacier-date (corrected data)

Rule: on dates with a non-empty T32VLP image of a glacier, its T32VMP image (a smaller copy of the same ground) is not scored. Leak-free (mixed only): also without the test images whose T32VMP copy is in training/validation.

## End-of-Summer / spatial

max |IoU reported-rescore - RERUN_REPORT_fix| = 6.2e-07

| method | IoU reported | IoU dedup | P / R / F1 dedup |
|---|---|---|---|
| NIR | 0.8815 | 0.8790 | 0.898 / 0.976 / 0.936 |
| SNOMAP | 0.8833 | 0.8814 | 0.901 / 0.976 / 0.937 |
| KMeans | 0.8842 | 0.8829 | 0.905 / 0.973 / 0.938 |
| SVM | 0.8714 | 0.8709 | 0.882 / 0.986 / 0.931 |
| RandomForest | 0.8808 | 0.8768 | 0.903 / 0.968 / 0.934 |
| GradientBoosting | 0.8772 | 0.8753 | 0.896 / 0.974 / 0.933 |
| UNet | 0.9289 | 0.9262 | 0.958 / 0.966 / 0.962 |
- reported: 29 images, 3 groups; U-Net - KMeans = +4.47 points, 95% CI [+3.8, +18.8], positive in 100.0%
- dedup: 25 images, 3 groups; U-Net - KMeans = +4.33 points, 95% CI [+3.5, +18.8], positive in 100.0%
- dedup snowline: U-Net dist 14/149 m vs KMeans 32/316 m; SLA bias U-Net +7 (abs 18) m, pixel-wise -37 to -15 m
- dropped (dedup): 22082017_T32VMP_norway_Nigardsbreen, 26072018_T32VMP_norway_Nigardsbreen, 26082020_T32VMP_norway_Nigardsbreen, 31082022_T32VMP_norway_Nigardsbreen

## End-of-Summer / temporal

max |IoU reported-rescore - RERUN_REPORT_fix| = 1.2e-06

| method | IoU reported | IoU dedup | P / R / F1 dedup |
|---|---|---|---|
| NIR | 0.8698 | 0.8686 | 0.882 / 0.983 / 0.930 |
| SNOMAP | 0.8699 | 0.8687 | 0.882 / 0.983 / 0.930 |
| KMeans | 0.8657 | 0.8650 | 0.881 / 0.980 / 0.928 |
| SVM | 0.8609 | 0.8640 | 0.868 / 0.994 / 0.927 |
| RandomForest | 0.8636 | 0.8631 | 0.890 / 0.967 / 0.926 |
| GradientBoosting | 0.8686 | 0.8692 | 0.893 / 0.970 / 0.930 |
| UNet | 0.9285 | 0.9285 | 0.948 / 0.979 / 0.963 |
- reported: 15 images, 13 groups; U-Net - SNOMAP = +5.87 points, 95% CI [+3.9, +11.7], positive in 100.0%
- dedup: 13 images, 13 groups; U-Net - GradientBoosting = +5.93 points, 95% CI [+3.6, +11.9], positive in 100.0%
- dedup snowline: U-Net dist 20/160 m vs GradientBoosting 75/328 m; SLA bias U-Net +6 (abs 25) m, pixel-wise -64 to -18 m
- dropped (dedup): 26082020_T32VMP_norway_Nigardsbreen, 26082020_T32VMP_norway_Tunsbergdalsbreen

## End-of-Summer / mixed

max |IoU reported-rescore - RERUN_REPORT_fix| = 1.9e-07

| method | IoU reported | IoU dedup | IoU leak-free | P / R / F1 dedup |
|---|---|---|---|---|
| NIR | 0.8773 | 0.8773 | 0.8413 | 0.900 / 0.972 / 0.935 |
| SNOMAP | 0.8777 | 0.8777 | 0.8420 | 0.901 / 0.972 / 0.935 |
| KMeans | 0.8715 | 0.8715 | 0.8326 | 0.887 / 0.980 / 0.931 |
| SVM | 0.8858 | 0.8858 | 0.8504 | 0.904 / 0.977 / 0.939 |
| RandomForest | 0.8885 | 0.8885 | 0.8442 | 0.928 / 0.954 / 0.941 |
| GradientBoosting | 0.8859 | 0.8859 | 0.8429 | 0.918 / 0.962 / 0.940 |
| UNet | 0.9447 | 0.9447 | 0.9208 | 0.961 / 0.982 / 0.972 |
- reported: 22 images, 22 groups; U-Net - RandomForest = +5.63 points, 95% CI [+4.0, +8.5], positive in 100.0%
- dedup: 22 images, 22 groups; U-Net - RandomForest = +5.63 points, 95% CI [+4.1, +8.7], positive in 100.0%
- leak-free: 19 images, 19 groups; U-Net - SVM = +7.04 points, 95% CI [+5.3, +10.2], positive in 100.0%
- dedup snowline: U-Net dist 10/91 m vs RandomForest 32/226 m; SLA bias U-Net +1 (abs 8) m, pixel-wise -40 to -0 m
- dropped (dedup): 
- dropped additionally (leak-free): 22082017_T32VLP_norway_Tunsbergdalsbreen, 26082020_T32VLP_norway_Nigardsbreen, 31082022_T32VLP_norway_Nigardsbreen

## All-Year / spatial

max |IoU reported-rescore - RERUN_REPORT_fix| = 0.0e+00

| method | IoU reported | IoU dedup | P / R / F1 dedup |
|---|---|---|---|
| NIR | 0.8174 | 0.8138 | 0.921 / 0.875 / 0.897 |
| SNOMAP | 0.8191 | 0.8156 | 0.924 / 0.875 / 0.898 |
| KMeans | 0.8183 | 0.8141 | 0.928 / 0.869 / 0.897 |
| SVM | 0.9447 | 0.9520 | 0.966 / 0.985 / 0.975 |
| RandomForest | 0.9443 | 0.9513 | 0.959 / 0.991 / 0.975 |
| GradientBoosting | 0.9430 | 0.9512 | 0.956 / 0.995 / 0.975 |
| UNet | 0.9717 | 0.9752 | 0.987 / 0.988 / 0.987 |
- reported: 70 images, 3 groups; U-Net - SVM = +2.70 points, 95% CI [+2.6, +2.7], positive in 100.0%
- dedup: 66 images, 3 groups; U-Net - SVM = +2.33 points, 95% CI [+2.2, +2.7], positive in 100.0%
- dedup snowline: U-Net dist 20/139 m vs SVM 40/357 m
- dropped (dedup): 22082017_T32VMP_norway_Nigardsbreen_RGI60-08_01126, 26072018_T32VMP_norway_Nigardsbreen_RGI60-08_01126, 26082020_T32VMP_norway_Nigardsbreen_RGI60-08_01126, 31082022_T32VMP_norway_Nigardsbreen_RGI60-08_01126

## All-Year / temporal

max |IoU reported-rescore - RERUN_REPORT_fix| = 0.0e+00

| method | IoU reported | IoU dedup | P / R / F1 dedup |
|---|---|---|---|
| NIR | 0.7665 | 0.7787 | 0.779 / 1.000 / 0.876 |
| SNOMAP | 0.7805 | 0.7924 | 0.793 / 0.999 / 0.884 |
| KMeans | 0.7662 | 0.7784 | 0.778 / 1.000 / 0.875 |
| SVM | 0.9307 | 0.9339 | 0.966 / 0.965 / 0.966 |
| RandomForest | 0.9318 | 0.9350 | 0.962 / 0.971 / 0.966 |
| GradientBoosting | 0.9349 | 0.9389 | 0.961 / 0.976 / 0.968 |
| UNet | 0.9611 | 0.9635 | 0.977 / 0.986 / 0.981 |
- reported: 83 images, 46 groups; U-Net - GradientBoosting = +2.62 points, 95% CI [+1.2, +4.4], positive in 100.0%
- dedup: 81 images, 46 groups; U-Net - GradientBoosting = +2.46 points, 95% CI [+1.2, +4.5], positive in 100.0%
- dedup snowline: U-Net dist 28/201 m vs GradientBoosting 51/383 m
- dedup season split: NIR 1.000/0.555, SNOMAP 0.999/0.575, KMeans 1.000/0.554, SVM 1.000/0.824, RandomForest 1.000/0.828, GradientBoosting 1.000/0.839, UNet 1.000/0.901
- dropped (dedup): 26082020_T32VMP_norway_Nigardsbreen_RGI60-08_01126, 26082020_T32VMP_norway_Tunsbergdalsbreen_RGI60-08_00434

## All-Year / mixed

max |IoU reported-rescore - RERUN_REPORT_fix| = 4.9e-06

| method | IoU reported | IoU dedup | IoU leak-free | P / R / F1 dedup |
|---|---|---|---|---|
| NIR | 0.8773 | 0.8773 | 0.8413 | 0.900 / 0.972 / 0.935 |
| SNOMAP | 0.8777 | 0.8777 | 0.8420 | 0.901 / 0.972 / 0.935 |
| KMeans | 0.8787 | 0.8787 | 0.8434 | 0.906 / 0.967 / 0.935 |
| SVM | 0.8835 | 0.8835 | 0.8462 | 0.923 / 0.953 / 0.938 |
| RandomForest | 0.8874 | 0.8874 | 0.8419 | 0.924 / 0.957 / 0.940 |
| GradientBoosting | 0.8863 | 0.8863 | 0.8462 | 0.914 / 0.967 / 0.940 |
| UNet | 0.9371 | 0.9371 | 0.9096 | 0.954 / 0.982 / 0.968 |
- reported: 22 images, 22 groups; U-Net - RandomForest = +4.97 points, 95% CI [+3.3, +7.7], positive in 100.0%
- dedup: 22 images, 22 groups; U-Net - RandomForest = +4.97 points, 95% CI [+3.4, +7.7], positive in 100.0%
- leak-free: 19 images, 19 groups; U-Net - SVM = +6.34 points, 95% CI [+4.0, +9.4], positive in 100.0%
- dedup snowline: U-Net dist 14/105 m vs RandomForest 34/230 m; SLA bias U-Net +1 (abs 15) m, pixel-wise -41 to -6 m
- dropped (dedup): 
- dropped additionally (leak-free): 22082017_T32VLP_norway_Tunsbergdalsbreen, 26082020_T32VLP_norway_Nigardsbreen, 31082022_T32VLP_norway_Nigardsbreen

