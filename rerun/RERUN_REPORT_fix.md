# R1 re-run vs. paper (test IoU, pooled)

46/60 cells re-run. Within ±0.01 of the paper: 17; within ±0.02: 17; off by more than 0.05: 17.

Protocol: rerun/PROTOCOL.md. Per-run details (thresholds, K, seeds, epochs, data files, code commit): rerun/results/.

| method | scenario | paper IoU | re-run IoU | Δ | re-run P | re-run R | re-run F1 | seeds | selected |
|---|---|---|---|---|---|---|---|---|---|
| NIR | End-of-Summer/spatial | 0.8418 | 0.8815 | +0.0397 | 0.9007 | 0.9763 | 0.9370 | 1 | {"tau_nir": 0.51} |
| NIR | End-of-Summer/temporal | 0.8784 | 0.8698 | -0.0086 | 0.8812 | 0.9853 | 0.9304 | 1 | {"tau_nir": 0.51} |
| NIR | End-of-Summer/mixed | 0.8695 | 0.8773 | +0.0078 | 0.9005 | 0.9716 | 0.9347 | 1 | {"tau_nir": 0.5} |
| NIR | All-Year/spatial | 0.7541 | 0.8174 | +0.0633 | 0.9126 | 0.8869 | 0.8995 | 1 | {"tau_nir": 0.39} |
| NIR | All-Year/temporal | 0.5886 | 0.7665 | +0.1779 | 0.7665 | 1.0000 | 0.8678 | 1 | {"tau_nir": 0.03} |
| NIR | All-Year/mixed | 0.5923 | 0.8773 | +0.2850 | 0.9005 | 0.9716 | 0.9347 | 1 | {"tau_nir": 0.5} |
| SNOMAP | End-of-Summer/spatial | 0.8428 | 0.8784 | +0.0356 | 0.9046 | 0.9680 | 0.9352 | 1 | {"tau_ndsi": 0.82, "tau_nir": 0.51} |
| SNOMAP | End-of-Summer/temporal | 0.8788 | 0.0771 | -0.8017 | 0.6479 | 0.0805 | 0.1432 | 1 | {"tau_ndsi": 0.93, "tau_nir": 0.51} |
| SNOMAP | End-of-Summer/mixed | 0.8754 | 0.8794 | +0.0040 | 0.9047 | 0.9691 | 0.9358 | 1 | {"tau_ndsi": 0.83, "tau_nir": 0.5} |
| SNOMAP | All-Year/spatial | 0.8767 | 0.8192 | -0.0575 | 0.9148 | 0.8869 | 0.9006 | 1 | {"tau_ndsi": 0.2, "tau_nir": 0.39} |
| SNOMAP | All-Year/temporal | 0.6727 | 0.7262 | +0.0535 | 0.7710 | 0.9258 | 0.8414 | 1 | {"tau_ndsi": 0.57, "tau_nir": 0.03} |
| SNOMAP | All-Year/mixed | 0.6356 | 0.8794 | +0.2438 | 0.9047 | 0.9691 | 0.9358 | 1 | {"tau_ndsi": 0.83, "tau_nir": 0.5} |
| KMeans | End-of-Summer/spatial | 0.8452 | 0.8842 | +0.0390 | 0.9051 | 0.9746 | 0.9386 | 1 | {"K": 3} |
| KMeans | End-of-Summer/temporal | 0.8362 | 0.8657 | +0.0295 | 0.8796 | 0.9821 | 0.9280 | 1 | {"K": 5} |
| KMeans | End-of-Summer/mixed | 0.8781 | 0.8715 | -0.0066 | 0.8874 | 0.9799 | 0.9313 | 1 | {"K": 4} |
| KMeans | All-Year/spatial | 0.8268 | 0.8183 | -0.0085 | 0.9197 | 0.8813 | 0.9001 | 1 | {"K": 4} |
| KMeans | All-Year/temporal | 0.7964 | 0.7662 | -0.0302 | 0.7662 | 1.0000 | 0.8676 | 1 | {"K": 2} |
| KMeans | All-Year/mixed | 0.8484 | 0.8787 | +0.0303 | 0.9060 | 0.9668 | 0.9354 | 1 | {"K": 5} |
| SVM | End-of-Summer/spatial | 0.8459 | 0.8714 | +0.0255 | 0.8806 | 0.9881 | 0.9313 | 1 | {} |
| SVM | End-of-Summer/temporal | 0.8685 | 0.8609 | -0.0076 | 0.8648 | 0.9949 | 0.9253 | 1 | {} |
| SVM | End-of-Summer/mixed | 0.8832 | 0.8858 | +0.0026 | 0.9043 | 0.9773 | 0.9394 | 1 | {} |
| SVM | All-Year/spatial | 0.8573 | 0.9447 | +0.0874 | 0.9588 | 0.9846 | 0.9716 | 1 | {} |
| SVM | All-Year/temporal | 0.8547 | 0.9307 | +0.0760 | 0.9619 | 0.9664 | 0.9641 | 1 | {} |
| SVM | All-Year/mixed | 0.8750 | 0.8835 | +0.0085 | 0.9233 | 0.9535 | 0.9382 | 1 | {} |
| RandomForest | End-of-Summer/spatial | 0.8537 | 0.8808 | +0.0271 | 0.9025 | 0.9735 | 0.9366 | 1 | {} |
| RandomForest | End-of-Summer/temporal | 0.8694 | 0.8636 | -0.0058 | 0.8873 | 0.9700 | 0.9268 | 1 | {} |
| RandomForest | End-of-Summer/mixed | 0.8874 | 0.8885 | +0.0011 | 0.9281 | 0.9541 | 0.9409 | 1 | {} |
| RandomForest | All-Year/spatial | 0.8370 | 0.9443 | +0.1073 | 0.9521 | 0.9914 | 0.9714 | 1 | {} |
| RandomForest | All-Year/temporal | 0.8084 | 0.9318 | +0.1234 | 0.9575 | 0.9720 | 0.9647 | 1 | {} |
| RandomForest | All-Year/mixed | 0.8859 | 0.8874 | +0.0015 | 0.9241 | 0.9572 | 0.9403 | 1 | {} |
| GradientBoosting | End-of-Summer/spatial | 0.8459 | 0.8772 | +0.0313 | 0.8947 | 0.9782 | 0.9346 | 1 | {} |
| GradientBoosting | End-of-Summer/temporal | 0.8708 | 0.8686 | -0.0022 | 0.8894 | 0.9738 | 0.9297 | 1 | {} |
| GradientBoosting | End-of-Summer/mixed | 0.8828 | 0.8859 | +0.0031 | 0.9184 | 0.9616 | 0.9395 | 1 | {} |
| GradientBoosting | All-Year/spatial | 0.8338 | 0.9430 | +0.1092 | 0.9478 | 0.9947 | 0.9707 | 1 | {} |
| GradientBoosting | All-Year/temporal | 0.8423 | 0.9349 | +0.0926 | 0.9557 | 0.9772 | 0.9663 | 1 | {} |
| GradientBoosting | All-Year/mixed | 0.8636 | 0.8863 | +0.0227 | 0.9142 | 0.9667 | 0.9397 | 1 | {} |
| UNet | End-of-Summer/spatial | 0.8936 | — | — | — | — | — | 0 |  |
| UNet | End-of-Summer/temporal | 0.9275 | — | — | — | — | — | 0 |  |
| UNet | End-of-Summer/mixed | 0.9418 | — | — | — | — | — | 0 |  |
| UNet | All-Year/spatial | 0.9024 | — | — | — | — | — | 0 |  |
| UNet | All-Year/temporal | 0.9057 | — | — | — | — | — | 0 |  |
| UNet | All-Year/mixed | 0.9292 | — | — | — | — | — | 0 |  |
| UNet_orig | End-of-Summer/spatial | 0.8936 | 0.9289 ± 0.0044 | +0.0353 | 0.9570 | 0.9694 | 0.9631 | 3 | {} |
| UNet_orig | End-of-Summer/temporal | 0.9275 | 0.9285 ± 0.0011 | +0.0010 | 0.9453 | 0.9813 | 0.9629 | 3 | {} |
| UNet_orig | End-of-Summer/mixed | 0.9418 | 0.9447 ± 0.0030 | +0.0029 | 0.9614 | 0.9820 | 0.9716 | 3 | {} |
| UNet_orig | All-Year/spatial | 0.9024 | 0.9019 ± 0.0044 | -0.0005 | 0.9650 | 0.9325 | 0.9484 | 3 | {} |
| UNet_orig | All-Year/temporal | 0.9057 | 0.9385 ± 0.0022 | +0.0328 | 0.9601 | 0.9766 | 0.9683 | 3 | {} |
| UNet_orig | All-Year/mixed | 0.9292 | 0.9371 ± 0.0032 | +0.0079 | 0.9539 | 0.9815 | 0.9675 | 3 | {} |
| UNet_snownn | End-of-Summer/spatial | 0.8936 | — | — | — | — | — | 0 |  |
| UNet_snownn | End-of-Summer/temporal | 0.9275 | — | — | — | — | — | 0 |  |
| UNet_snownn | End-of-Summer/mixed | 0.9418 | — | — | — | — | — | 0 |  |
| UNet_snownn | All-Year/spatial | 0.9024 | 0.9717 ± 0.0007 | +0.0693 | 0.9844 | 0.9869 | 0.9857 | 3 | {} |
| UNet_snownn | All-Year/temporal | 0.9057 | 0.9611 ± 0.0007 | +0.0554 | 0.9737 | 0.9867 | 0.9802 | 3 | {} |
| UNet_snownn | All-Year/mixed | 0.9292 | — | — | — | — | — | 0 |  |
| UNet_orig_raw | End-of-Summer/spatial | 0.8936 | — | — | — | — | — | 0 |  |
| UNet_orig_raw | End-of-Summer/temporal | 0.9275 | — | — | — | — | — | 0 |  |
| UNet_orig_raw | End-of-Summer/mixed | 0.9418 | — | — | — | — | — | 0 |  |
| UNet_orig_raw | All-Year/spatial | 0.9024 | 0.9710 ± 0.0001 | +0.0686 | 0.9829 | 0.9877 | 0.9853 | 3 | {} |
| UNet_orig_raw | All-Year/temporal | 0.9057 | 0.9600 ± 0.0023 | +0.0543 | 0.9704 | 0.9890 | 0.9796 | 3 | {} |
| UNet_orig_raw | All-Year/mixed | 0.9292 | — | — | — | — | — | 0 |  |

## U-Net with the original code configuration: original metrics

`UNet_orig` = configuration of the code/models behind the published cells (rerun/run_unet.py --config original). Besides the common metric (pooled, valid pixels) the original code's metrics are given: pooled over all pixels incl. padding (snow_nn.ipynb, End-of-Summer) and mean per-tile IoU `iou_m` (snowNN_12112025.ipynb, All-Year).

| scenario | paper IoU | pooled, valid px | pooled, all px | mean per-tile iou_m | seeds |
|---|---|---|---|---|---|
| End-of-Summer/spatial | 0.8936 | 0.9289 | 0.9289 | 0.8477 | 3 |
| End-of-Summer/temporal | 0.9275 | 0.9285 | 0.9285 | 0.8869 | 3 |
| End-of-Summer/mixed | 0.9418 | 0.9447 | 0.9447 | 0.8864 | 3 |
| All-Year/spatial | 0.9024 | 0.9019 | 0.9015 | 0.8510 | 3 |
| All-Year/temporal | 0.9057 | 0.9385 | 0.9379 | 0.8910 | 3 |
| All-Year/mixed | 0.9292 | 0.9371 | 0.9369 | 0.8655 | 3 |
| All-Year/spatial | 0.9024 | 0.9717 | 0.9717 | 0.9251 | 3 |
| All-Year/temporal | 0.9057 | 0.9611 | 0.9610 | 0.9307 | 3 |
| All-Year/spatial | 0.9024 | 0.9710 | 0.9706 | 0.9239 | 3 |
| All-Year/temporal | 0.9057 | 0.9600 | 0.9588 | 0.9326 | 3 |

## Topographic features (ArcticDEM elevation, slope): test IoU

Channels rebuilt with rerun/build_topo.py (data_Norway_topo/); U-Net = original configuration, mean of seeds. Δ in IoU points relative to optical.

| method | scenario | optical | +DEM | +DEM+slope | Δ DEM | Δ DEM+slope | seeds |
|---|---|---|---|---|---|---|---|
| SVM | End-of-Summer/spatial | 0.8714 | 0.8652 | 0.8726 | -0.6 | +0.1 | 1 |
| SVM | End-of-Summer/temporal | 0.8609 | 0.8741 | 0.8784 | +1.3 | +1.7 | 1 |
| SVM | End-of-Summer/mixed | 0.8858 | 0.8913 | 0.8987 | +0.6 | +1.3 | 1 |
| SVM | All-Year/mixed | 0.8835 | 0.8889 | 0.9007 | +0.5 | +1.7 | 1 |
| RandomForest | End-of-Summer/spatial | 0.8808 | 0.8771 | 0.8872 | -0.4 | +0.6 | 1 |
| RandomForest | End-of-Summer/temporal | 0.8636 | 0.8834 | 0.8870 | +2.0 | +2.3 | 1 |
| RandomForest | End-of-Summer/mixed | 0.8885 | 0.8935 | 0.9028 | +0.5 | +1.4 | 1 |
| RandomForest | All-Year/mixed | 0.8874 | 0.8937 | 0.9016 | +0.6 | +1.4 | 1 |
| GradientBoosting | End-of-Summer/spatial | 0.8772 | 0.8731 | 0.8851 | -0.4 | +0.8 | 1 |
| GradientBoosting | End-of-Summer/temporal | 0.8686 | 0.8822 | 0.7543 | +1.4 | -11.4 | 1 |
| GradientBoosting | End-of-Summer/mixed | 0.8859 | 0.8962 | 0.9028 | +1.0 | +1.7 | 1 |
| GradientBoosting | All-Year/mixed | 0.8863 | 0.8949 | 0.8997 | +0.9 | +1.3 | 1 |
| UNet_orig | End-of-Summer/spatial | 0.9289 | 0.9275 | 0.9313 | -0.1 | +0.2 | 3 |
| UNet_orig | End-of-Summer/temporal | 0.9285 | 0.9240 | 0.9216 | -0.5 | -0.7 | 3 |
| UNet_orig | End-of-Summer/mixed | 0.9447 | 0.9426 | 0.9465 | -0.2 | +0.2 | 3 |
| UNet_orig | All-Year/mixed | 0.9371 | 0.9298 | 0.9323 | -0.7 | -0.5 | 3 |
