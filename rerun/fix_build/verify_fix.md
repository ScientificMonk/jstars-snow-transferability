# Radiometric fix: original vs corrected tiles

Problems: 6

* Spatial_norway_train.hdf5/28082021_T32VMP_norway_Austdalsbreen_tile_0_0: fit failed
* Temporal_norway_train.hdf5/28082021_T32VMP_norway_Austdalsbreen_tile_0_0: fit failed
* Mixed_norway_test.hdf5/28082021_T32VMP_norway_Austdalsbreen_tile_0_0: fit failed
* annual_spatial_train.hdf5/28082021_T32VMP_norway_Austdalsbreen_RGI60-08_01286_tile_0_0: fit failed
* annual_temporal_test.hdf5/28082021_T32VMP_norway_Austdalsbreen_RGI60-08_01286_tile_0_0: fit failed
* annual_mixed_test.hdf5/28082021_T32VMP_norway_Austdalsbreen_tile_0_0: fit failed

| dataset | date | S2 tile | tiles | original conversion | a (B2 B3 B4 B8 B11 B12) | b |
|---|---|---|---|---|---|---|
| Mixed_norway | 20170822 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 0.0 0.0 -0.0 |
| Mixed_norway | 20170822 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 0.0 -0.0 -0.0 |
| Mixed_norway | 20180726 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 -0.0 0.0 0.0 |
| Mixed_norway | 20180726 | T32VMP | 27 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 -0.0 0.0 0.0 -0.0 |
| Mixed_norway | 20190802 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 0.0 0.0 |
| Mixed_norway | 20190805 | T32VMP | 27 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 -0.0 |
| Mixed_norway | 20190827 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 0.0 0.0 0.0 -0.0 -0.0 |
| Mixed_norway | 20200826 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 0.0 0.0 -0.0 0.0 0.0 |
| Mixed_norway | 20200826 | T32VMP | 38 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 0.0 -0.0 0.0 |
| Mixed_norway | 20210722 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 0.0 |
| Mixed_norway | 20210826 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 0.0 -0.0 |
| Mixed_norway | 20210828 | T32VMP | 24 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 -0.0 0.0 |
| Mixed_norway | 20220831 | T32VLP | 42 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| Mixed_norway | 20220831 | T32VMP | 39 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| Spatial_norway | 20170822 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 0.0 0.0 -0.0 |
| Spatial_norway | 20170822 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 0.0 -0.0 -0.0 |
| Spatial_norway | 20180726 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 -0.0 0.0 0.0 |
| Spatial_norway | 20180726 | T32VMP | 27 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 -0.0 0.0 0.0 -0.0 |
| Spatial_norway | 20190802 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 0.0 0.0 |
| Spatial_norway | 20190805 | T32VMP | 27 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 -0.0 |
| Spatial_norway | 20190827 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 0.0 0.0 0.0 -0.0 -0.0 |
| Spatial_norway | 20200826 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 0.0 0.0 -0.0 0.0 0.0 |
| Spatial_norway | 20200826 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 0.0 0.0 0.0 |
| Spatial_norway | 20210722 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 0.0 |
| Spatial_norway | 20210826 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 0.0 -0.0 |
| Spatial_norway | 20210828 | T32VMP | 24 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 -0.0 0.0 |
| Spatial_norway | 20220831 | T32VLP | 42 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| Spatial_norway | 20220831 | T32VMP | 39 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| Temporal_norway | 20170822 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 0.0 0.0 -0.0 |
| Temporal_norway | 20170822 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 0.0 -0.0 -0.0 |
| Temporal_norway | 20180726 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 -0.0 0.0 0.0 |
| Temporal_norway | 20180726 | T32VMP | 27 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 -0.0 0.0 0.0 -0.0 |
| Temporal_norway | 20190802 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 0.0 0.0 |
| Temporal_norway | 20190805 | T32VMP | 27 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 -0.0 |
| Temporal_norway | 20190827 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 0.0 0.0 0.0 -0.0 -0.0 |
| Temporal_norway | 20200826 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 0.0 0.0 -0.0 0.0 0.0 |
| Temporal_norway | 20200826 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 0.0 0.0 0.0 |
| Temporal_norway | 20210722 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 0.0 |
| Temporal_norway | 20210826 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 0.0 -0.0 |
| Temporal_norway | 20210828 | T32VMP | 24 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 -0.0 0.0 |
| Temporal_norway | 20220831 | T32VLP | 42 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| Temporal_norway | 20220831 | T32VMP | 39 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| annual_mixed | 20170303 | T32VLP | 4 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.525 1.594 | 0.045 0.044 0.036 0.036 0.152 0.159 |
| annual_mixed | 20170414 | T32VLP | 27 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.525 1.594 | 0.045 0.044 0.036 0.036 0.152 0.159 |
| annual_mixed | 20170501 | T32VMP | 2 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.525 1.594 | 0.045 0.044 0.036 0.036 0.152 0.159 |
| annual_mixed | 20170822 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 0.0 0.0 -0.0 |
| annual_mixed | 20170822 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 0.0 -0.0 -0.0 |
| annual_mixed | 20171018 | T32VMP | 9 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.525 1.594 | 0.045 0.044 0.036 0.036 0.152 0.159 |
| annual_mixed | 20180310 | T32VLP | 27 | corrected: rescaled | 0.444 0.437 0.356 0.353 1.523 1.594 | -0.0 -0.0 0.0 -0.0 0.0 0.0 |
| annual_mixed | 20180310 | T32VMP | 7 | corrected: rescaled | 0.444 0.437 0.355 0.353 1.521 1.59 | -0.0 -0.0 -0.0 0.0 0.0 0.0 |
| annual_mixed | 20180411 | T32VMP | 2 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.525 1.594 | 0.045 0.044 0.036 0.036 0.152 0.159 |
| annual_mixed | 20180726 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 -0.0 0.0 0.0 |
| annual_mixed | 20180726 | T32VMP | 27 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 -0.0 0.0 0.0 -0.0 |
| annual_mixed | 20181029 | T32VMP | 5 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.525 1.594 | 0.045 0.044 0.036 0.036 0.152 0.159 |
| annual_mixed | 20190422 | T32VMP | 5 | corrected: rescaled | 0.449 0.442 0.36 0.358 1.525 1.593 | -0.001 -0.0 -0.001 -0.001 -0.0 0.0 |
| annual_mixed | 20190802 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 0.0 0.0 |
| annual_mixed | 20190805 | T32VMP | 27 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 -0.0 |
| annual_mixed | 20190827 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 0.0 0.0 0.0 -0.0 -0.0 |
| annual_mixed | 20200321 | T32VMP | 11 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.525 1.594 | 0.045 0.044 0.036 0.036 0.152 0.159 |
| annual_mixed | 20200520 | T32VMP | 4 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.525 1.594 | 0.045 0.044 0.036 0.036 0.152 0.159 |
| annual_mixed | 20200826 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 0.0 0.0 -0.0 0.0 0.0 |
| annual_mixed | 20200826 | T32VMP | 38 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 0.0 -0.0 0.0 |
| annual_mixed | 20201015 | T32VLP | 8 | corrected: rescaled | 0.444 0.437 0.356 0.353 1.524 1.591 | -0.0 -0.0 -0.0 -0.0 0.0 0.0 |
| annual_mixed | 20210411 | T32VLP | 15 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.526 1.594 | 0.0 0.0 -0.0 0.0 -0.0 -0.0 |
| annual_mixed | 20210430 | T32VMP | 2 | corrected: rescaled | 0.444 0.437 0.355 0.353 1.529 1.593 | -0.0 -0.0 0.0 0.0 -0.0 0.0 |
| annual_mixed | 20210528 | T32VMP | 4 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.525 1.594 | 0.0 0.0 -0.0 0.0 0.0 -0.0 |
| annual_mixed | 20210722 | T32VMP | 39 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 0.0 |
| annual_mixed | 20210826 | T32VLP | 42 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 0.0 -0.0 |
| annual_mixed | 20210828 | T32VMP | 24 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 -0.0 0.0 |
| annual_mixed | 20220312 | T32VLP | 23 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.524 1.592 | 0.045 0.044 0.036 0.036 0.153 0.16 |
| annual_mixed | 20220321 | T32VMP | 3 | corrected: rescaled | 0.449 0.442 0.36 0.357 1.525 1.594 | 0.045 0.044 0.036 0.036 0.152 0.159 |
| annual_mixed | 20220401 | T32VLP | 8 | corrected: rescaled | 0.45 0.442 0.36 0.357 1.526 1.596 | 0.044 0.044 0.036 0.035 0.152 0.159 |
| annual_mixed | 20220418 | T32VMP | 2 | corrected: rescaled | 0.451 0.443 0.361 0.359 1.506 1.593 | 0.044 0.044 0.036 0.035 0.154 0.16 |
| annual_mixed | 20220423 | T32VMP | 2 | corrected: rescaled | 0.449 0.443 0.36 0.357 1.528 1.594 | 0.044 0.044 0.036 0.036 0.152 0.159 |
| annual_mixed | 20220831 | T32VLP | 42 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| annual_mixed | 20220831 | T32VMP | 39 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| annual_spatial | 20170208 | T32VMP | 25 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20170211 | T32VLP | 34 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20170211 | T32VMP | 13 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20170303 | T32VLP | 34 | corrected: rescaled | 0.363 0.357 0.356 0.356 0.766 0.77 | 0.0 0.0 -0.0 -0.0 -0.0 -0.0 |
| annual_spatial | 20170303 | T32VMP | 13 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20170822 | T32VLP | 34 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 0.0 0.0 0.0 0.0 -0.0 |
| annual_spatial | 20170822 | T32VMP | 45 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 -0.0 -0.0 -0.0 -0.0 |
| annual_spatial | 20180726 | T32VLP | 34 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 0.0 0.0 0.0 |
| annual_spatial | 20180726 | T32VMP | 33 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 -0.0 |
| annual_spatial | 20181118 | T32VMP | 13 | corrected: rescaled | 0.36 0.353 0.353 0.353 0.765 0.771 | 0.0 0.0 0.0 0.0 -0.0 0.0 |
| annual_spatial | 20181120 | T32VLP | 34 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20181120 | T32VMP | 25 | corrected: rescaled | 0.364 0.358 0.358 0.358 0.77 0.773 | -0.0 -0.0 -0.0 0.0 -0.0 0.0 |
| annual_spatial | 20190121 | T32VMP | 16 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20190205 | T32VMP | 20 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20190422 | T32VMP | 7 | corrected: rescaled | 0.363 0.357 0.357 0.356 0.766 0.772 | 0.001 0.0 0.0 0.001 0.0 0.0 |
| annual_spatial | 20190802 | T32VMP | 45 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 0.0 0.0 0.0 |
| annual_spatial | 20190805 | T32VMP | 33 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 -0.0 0.0 |
| annual_spatial | 20190827 | T32VLP | 34 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 0.0 -0.0 -0.0 |
| annual_spatial | 20191115 | T32VMP | 25 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20200826 | T32VLP | 34 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 -0.0 0.0 0.0 -0.0 |
| annual_spatial | 20200826 | T32VMP | 45 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 -0.0 0.0 0.0 -0.0 |
| annual_spatial | 20210103 | T32VLP | 34 | corrected: rescaled | 0.36 0.353 0.353 0.353 0.767 0.772 | -0.0 -0.0 -0.0 -0.0 0.0 0.0 |
| annual_spatial | 20210103 | T32VMP | 11 | corrected: rescaled | 0.359 0.353 0.353 0.353 0.766 0.772 | 0.0 0.0 0.0 -0.0 -0.0 -0.0 |
| annual_spatial | 20210113 | T32VLP | 34 | corrected: rescaled | 0.36 0.353 0.353 0.353 0.767 0.773 | -0.0 -0.0 0.0 -0.0 0.0 0.0 |
| annual_spatial | 20210204 | T32VMP | 20 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20210205 | T32VLP | 34 | corrected: rescaled | 0.359 0.353 0.352 0.353 0.765 0.773 | 0.0 0.0 0.0 0.0 0.0 0.0 |
| annual_spatial | 20210205 | T32VMP | 13 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20210722 | T32VMP | 45 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 0.0 |
| annual_spatial | 20210826 | T32VLP | 34 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 0.0 -0.0 |
| annual_spatial | 20210828 | T32VMP | 24 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 -0.0 0.0 |
| annual_spatial | 20220831 | T32VLP | 34 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| annual_spatial | 20220831 | T32VMP | 45 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| annual_spatial | 20221117 | T32VLP | 34 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20221117 | T32VMP | 13 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.768 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20221204 | T32VLP | 34 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_spatial | 20221204 | T32VMP | 25 | corrected: rescaled | 0.362 0.355 0.356 0.356 0.767 0.773 | 0.037 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20170208 | T32VMP | 25 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20170211 | T32VLP | 34 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20170211 | T32VMP | 13 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20170303 | T32VLP | 34 | corrected: rescaled | 0.363 0.357 0.356 0.356 0.766 0.77 | 0.0 0.0 -0.0 -0.0 -0.0 -0.0 |
| annual_temporal | 20170303 | T32VMP | 13 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20170822 | T32VLP | 34 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 0.0 0.0 0.0 0.0 -0.0 |
| annual_temporal | 20170822 | T32VMP | 45 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 -0.0 -0.0 -0.0 -0.0 |
| annual_temporal | 20180726 | T32VLP | 34 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.0 -0.0 -0.0 0.0 0.0 0.0 |
| annual_temporal | 20180726 | T32VMP | 33 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 -0.0 |
| annual_temporal | 20181118 | T32VMP | 13 | corrected: rescaled | 0.36 0.353 0.353 0.353 0.765 0.771 | 0.0 0.0 0.0 0.0 -0.0 0.0 |
| annual_temporal | 20181120 | T32VLP | 34 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20181120 | T32VMP | 25 | corrected: rescaled | 0.364 0.358 0.358 0.358 0.77 0.773 | -0.0 -0.0 -0.0 0.0 -0.0 0.0 |
| annual_temporal | 20190121 | T32VMP | 16 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20190205 | T32VMP | 20 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20190422 | T32VMP | 7 | corrected: rescaled | 0.363 0.357 0.357 0.356 0.766 0.772 | 0.001 0.0 0.0 0.001 0.0 0.0 |
| annual_temporal | 20190802 | T32VMP | 45 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 0.0 0.0 0.0 |
| annual_temporal | 20190805 | T32VMP | 33 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 -0.0 0.0 |
| annual_temporal | 20190827 | T32VLP | 34 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 0.0 -0.0 -0.0 |
| annual_temporal | 20191115 | T32VMP | 25 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20200826 | T32VLP | 34 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 -0.0 0.0 0.0 -0.0 |
| annual_temporal | 20200826 | T32VMP | 45 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 -0.0 0.0 0.0 -0.0 |
| annual_temporal | 20210103 | T32VLP | 34 | corrected: rescaled | 0.36 0.353 0.353 0.353 0.767 0.772 | -0.0 -0.0 -0.0 -0.0 0.0 0.0 |
| annual_temporal | 20210103 | T32VMP | 11 | corrected: rescaled | 0.359 0.353 0.353 0.353 0.766 0.772 | 0.0 0.0 0.0 -0.0 -0.0 -0.0 |
| annual_temporal | 20210113 | T32VLP | 34 | corrected: rescaled | 0.36 0.353 0.353 0.353 0.767 0.773 | -0.0 -0.0 0.0 -0.0 0.0 0.0 |
| annual_temporal | 20210204 | T32VMP | 20 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20210205 | T32VLP | 34 | corrected: rescaled | 0.359 0.353 0.352 0.353 0.765 0.773 | 0.0 0.0 0.0 0.0 0.0 0.0 |
| annual_temporal | 20210205 | T32VMP | 13 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20210722 | T32VMP | 45 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 -0.0 0.0 0.0 0.0 0.0 |
| annual_temporal | 20210826 | T32VLP | 34 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 0.0 -0.0 |
| annual_temporal | 20210828 | T32VMP | 24 | unchanged (correct) | 1.0 1.0 1.0 1.0 1.0 1.0 | -0.0 0.0 0.0 -0.0 -0.0 0.0 |
| annual_temporal | 20220831 | T32VLP | 34 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| annual_temporal | 20220831 | T32VMP | 45 | corrected: offset (+0.1) removed | 1.0 1.0 1.0 1.0 1.0 1.0 | 0.1 0.1 0.1 0.1 0.1 0.1 |
| annual_temporal | 20221117 | T32VLP | 34 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20221117 | T32VMP | 13 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.768 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20221204 | T32VLP | 34 | corrected: rescaled | 0.364 0.357 0.357 0.357 0.767 0.772 | 0.036 0.036 0.036 0.036 0.077 0.077 |
| annual_temporal | 20221204 | T32VMP | 25 | corrected: rescaled | 0.362 0.355 0.356 0.356 0.767 0.773 | 0.037 0.036 0.036 0.036 0.077 0.077 |
