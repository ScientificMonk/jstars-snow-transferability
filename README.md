# Spatial and temporal transferability of snow-cover mapping models on Norwegian glaciers (Sentinel-2)

Code, configurations, random seeds, split assignments and per-run results for the paper

> P. Pandit et al., "Assessing Spatial and Temporal Transferability of Snow Cover Mapping Models on Norwegian
> Glaciers Using Sentinel-2 Imagery," *IEEE J. Sel. Topics Appl. Earth Observ. Remote Sens.* (under revision,
> manuscript JSTARS-2026-05832).

Seven methods (NIR threshold, SNOMAP, K-means, SVM, Random Forest, Gradient Boosting, U-Net) are compared on 13
glaciers in southern Norway under spatially independent, temporally independent and mixed splits of end-of-summer
and all-year Sentinel-2 Level-1C imagery (six scenarios).

## What is in this repository

| Folder / file | Content |
|---|---|
| `splits/` | Subset (train / val / test) of every sample in all six scenarios: one row per glacier image (glacier, date, Sentinel-2 tile) with Table I glacier number, RGI 6.0 and RGI 7.0 IDs, number of 256x256 patches and valid pixels (0 = no image data over the glacier; such entries enter no metric). Rows with image data give the counts of Table II of the paper (e.g. 92 glacier-date samples in Spatial-Summer, 154 in Spatial-AllYear). The `sample` column is the key used in the data files and keeps their original spelling. |
| `rerun/common.py` | Shared data loading, tile cropping, valid-pixel mask and pooled metrics used by every method |
| `rerun/run_thresholds.py`, `run_kmeans.py`, `run_classical.py`, `run_unet.py` | The seven methods (thresholds, K-means, SVM / RF / GB, U-Net) |
| `rerun/per_sample_eval.py`, `persample_summary.py`, `rescore.py` | Bootstrap intervals, snowline distance and snowline-altitude error |
| `rerun/rescore_dedup.py`, `eos_sample_list.py` | Re-scoring with one tile image per glacier-date (Nigardsbreen and Tunsbergdalsbreen lie in the overlap of tiles T32VLP and T32VMP); output `rerun/RERUN_DEDUP.*` |
| `rerun/folds_summary.py`, `compare_folds.py` | Leave-one-glacier-out and leave-one-year-out folds |
| `rerun/build_topo*.py` | ArcticDEM elevation and slope channels for the topography experiment |
| `rerun/build_fix.py`, `verify_fix.py`, `check_offset_*.py`, `fix_inventory.py` | Radiometric check and correction of the stored scenes against the Level-1C products (Sec. III-A) |
| `rerun/ts_*.py`, `fig7_region.py` | Nigardsbreen time series 2015-2026 (Figs. 7-9) and regional snowline maps (Fig. 10, Appendix Fig. 11) |
| `rerun/figures/` | Figure scripts: `fig3_class_balance.py` (Fig. 3), `fig6_topo_bars.py` (Fig. 6, IoU with optical, +DEM and +DEM+slope input), `ts_figures.py` (Figs. 7-9; Fig. 8c with elevation on the vertical axis, `TS_9C=lines` for the horizontal version) |
| `rerun/class_balance_r1.py`, `count_labels.py`, `labels_by_date.py`, `dates_by_scenario.py`, `export_splits.py`, `check_patch_overlap.py` | Data composition, label counts, split export, patch non-overlap check |
| `rerun/results_fix/`, `rerun/results_fix_persample/` | Per-run results (JSON) of all methods and scenarios on the corrected data |
| `rerun/RERUN_*_fix.*`, `rerun/RERUN_PERSAMPLE.*` | Result tables as reported in the paper |
| `rerun/timeseries/` | Snowline-altitude series, NVE mass balance used for comparison, trend statistics |
| `config/paths.yaml`, `hpc/` | Data paths and the GPU job scripts used on the cluster |

## Getting started

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-repro.txt              # thresholds, K-means, SVM / RF / GB, tables, figures
pip install tensorflow==2.13 keras==2.13.1         # only for the U-Net (GPU recommended)
```

Adapt the data and model paths in `config/paths.yaml` and `rerun/common.py`, then run e.g.
`R1_DATA=fix python3 rerun/run_thresholds.py`. The scripts write one JSON per method, scenario and seed to
`rerun/results_fix/`; the summary tables of the paper are produced by `rerun/make_tex_tables.py` and
`rerun/persample_summary.py`.

## Reproducibility settings

* Bands: B02, B03, B04, B08, B11, B12, Level-1C top-of-atmosphere reflectance,
  rho = (DN + RADIO_ADD_OFFSET) / 10000 (offset -1000 for processing baseline 04.00 and later).
* Metrics: TP, FP, FN pooled over all test pixels of a scenario (one confusion matrix); IoU = TP / (TP + FP + FN).
* U-Net: three training runs per scenario with random seeds 0, 1, 2 (TensorFlow 2.13); reported as mean +- s.d.
  Configurations as in Table XII of the paper.
* Classifier hyperparameters as in Table XII; thresholds and K-means K selected on the validation subset.
* Corrected data: run every script with `R1_DATA=fix`.

Typical call (CPU methods):

```bash
R1_DATA=fix python3 rerun/run_thresholds.py
R1_DATA=fix python3 rerun/run_classical.py
```

U-Net runs on a GPU (see `hpc/` and `rerun/submit_all.sh`).

## Data

* Sentinel-2 Level-1C: Copernicus Data Space Ecosystem (download script `rerun/topo_build/cdse_l1c.py`;
  credentials are read from `CDSE_USERNAME` / `CDSE_PASSWORD` or a prompt, never stored).
* ArcticDEM: Polar Geospatial Center. RGI 7.0 outlines: NSIDC.
* NVE glaciological mass balance of Nigardsbreen: NVE climate-indicator products.
* **Reference snow masks, split assignments, trained models and result files** are deposited on Zenodo
  upon acceptance of the paper (DOI: [10.5281/zenodo.24448827](https://doi.org/10.5281/zenodo.24448827)); until then they are available from the corresponding author
  on reasonable request.

## Notes

* Paths in `config/paths.yaml` and in some scripts point to the cluster where the experiments ran
  (`/mnt/ws_share/...`); adapt them to your machine.

## License

The code is released under the [MIT License](LICENSE). The data and models on Zenodo are released under CC BY 4.0.

## Citing

```bibtex
@article{pandit_snowtransferability,
  author  = {Pandit, P. and Schellenberger, T. and Callegari, M. and Bruzzone, L.},
  title   = {Assessing Spatial and Temporal Transferability of Snow Cover Mapping Models on Norwegian
             Glaciers Using Sentinel-2 Imagery},
  journal = {IEEE Journal of Selected Topics in Applied Earth Observations and Remote Sensing},
  note    = {Under review (manuscript JSTARS-2026-05832)}
}
```
