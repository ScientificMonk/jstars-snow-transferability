# Per-sample results (corrected data)

## End-of-Summer/spatial  (3 glacier groups)

| method | IoU [95% CI] | snowline dist. median / p90 (m) | SLA bias / abs (m) |
|---|---|---|---|
| NIR | 0.8815 [0.498, 0.900] | 36 / 282 | -30 / 33 |
| SNOMAP | 0.8833 [0.498, 0.900] | 32 / 282 | -28 / 32 |
| KMeans | 0.8842 [0.409, 0.902] | 32 / 314 | -38 / 39 |
| SVM | 0.8714 [0.411, 0.887] | 50 / 272 | -42 / 42 |
| RandomForest | 0.8808 [0.292, 0.898] | 40 / 242 | -22 / 28 |
| GradientBoosting | 0.8772 [0.336, 0.893] | 42 / 258 | -36 / 41 |
| UNet | 0.9289 [0.598, 0.940] | 14 / 143 | +8 / 17 |

U-Net - KMeans: +4.5 points, 95% CI [+3.8, +18.8], positive in 100.0% of resamples

## End-of-Summer/temporal  (15 sample groups)

| method | IoU [95% CI] | snowline dist. median / p90 (m) | SLA bias / abs (m) |
|---|---|---|---|
| NIR | 0.8698 [0.784, 0.906] | 71 / 389 | -70 / 70 |
| SNOMAP | 0.8699 [0.784, 0.906] | 71 / 389 | -70 / 70 |
| KMeans | 0.8657 [0.782, 0.901] | 82 / 393 | -67 / 67 |
| SVM | 0.8609 [0.779, 0.897] | 90 / 462 | -77 / 77 |
| RandomForest | 0.8636 [0.771, 0.903] | 71 / 269 | -51 / 51 |
| GradientBoosting | 0.8686 [0.788, 0.903] | 69 / 295 | -22 / 48 |
| UNet | 0.9285 [0.873, 0.951] | 20 / 149 | -0 / 25 |

U-Net - SNOMAP: +5.9 points, 95% CI [+3.9, +10.8], positive in 100.0% of resamples

## End-of-Summer/mixed  (22 sample groups)

| method | IoU [95% CI] | snowline dist. median / p90 (m) | SLA bias / abs (m) |
|---|---|---|---|
| NIR | 0.8773 [0.827, 0.901] | 38 / 281 | -29 / 29 |
| SNOMAP | 0.8777 [0.828, 0.901] | 38 / 282 | -29 / 29 |
| KMeans | 0.8715 [0.818, 0.896] | 45 / 342 | -40 / 40 |
| SVM | 0.8858 [0.839, 0.909] | 30 / 255 | -40 / 40 |
| RandomForest | 0.8885 [0.830, 0.916] | 32 / 226 | -0 / 24 |
| GradientBoosting | 0.8859 [0.829, 0.913] | 28 / 247 | -8 / 20 |
| UNet | 0.9447 [0.914, 0.960] | 10 / 91 | +1 / 8 |

U-Net - RandomForest: +5.6 points, 95% CI [+4.1, +8.6], positive in 100.0% of resamples

## All-Year/spatial  (3 glacier groups)

| method | IoU [95% CI] | snowline dist. median / p90 (m) | SLA bias / abs (m) |
|---|---|---|---|
| NIR | 0.8174 [0.244, 0.835] | 108 / 536 | - |
| SNOMAP | 0.8191 [0.244, 0.836] | 102 / 485 | - |
| KMeans | 0.8183 [0.224, 0.837] | 90 / 476 | - |
| SVM | 0.9447 [0.939, 0.952] | 40 / 326 | - |
| RandomForest | 0.9443 [0.927, 0.949] | 50 / 341 | - |
| GradientBoosting | 0.9430 [0.923, 0.949] | 50 / 344 | - |
| UNet | 0.9717 [0.965, 0.979] | 20 / 139 | - |

U-Net - SVM: +2.7 points, 95% CI [+2.6, +2.7], positive in 100.0% of resamples

## All-Year/temporal  (83 sample groups)

| method | IoU [95% CI] | snowline dist. median / p90 (m) | SLA bias / abs (m) | winter IoU | summer IoU |
|---|---|---|---|---|---|
| NIR | 0.7665 [0.665, 0.850] | 896 / 1568 | - | 1.0000 | 0.5535 |
| SNOMAP | 0.7805 [0.682, 0.860] | 201 / 888 | - | 0.9992 | 0.5736 |
| KMeans | 0.7662 [0.665, 0.850] | - | - | 1.0000 | 0.5530 |
| SVM | 0.9307 [0.889, 0.960] | 64 / 326 | - | 0.9999 | 0.8271 |
| RandomForest | 0.9318 [0.891, 0.961] | 57 / 304 | - | 1.0000 | 0.8310 |
| GradientBoosting | 0.9349 [0.898, 0.962] | 51 / 383 | - | 1.0000 | 0.8390 |
| UNet | 0.9611 [0.938, 0.977] | 28 / 200 | - | 1.0000 | 0.9012 |

U-Net - GradientBoosting: +2.6 points, 95% CI [+1.3, +4.5], positive in 100.0% of resamples

## All-Year/mixed  (22 sample groups)

| method | IoU [95% CI] | snowline dist. median / p90 (m) | SLA bias / abs (m) |
|---|---|---|---|
| NIR | 0.8773 [0.832, 0.901] | 38 / 281 | -29 / 29 |
| SNOMAP | 0.8777 [0.833, 0.901] | 38 / 282 | -29 / 29 |
| KMeans | 0.8787 [0.833, 0.901] | 34 / 291 | -41 / 41 |
| SVM | 0.8835 [0.836, 0.907] | 36 / 242 | -11 / 14 |
| RandomForest | 0.8874 [0.830, 0.917] | 34 / 230 | -6 / 18 |
| GradientBoosting | 0.8863 [0.836, 0.914] | 36 / 287 | -10 / 18 |
| UNet | 0.9371 [0.904, 0.955] | 14 / 105 | +1 / 15 |

U-Net - RandomForest: +5.0 points, 95% CI [+3.3, +7.7], positive in 100.0% of resamples

