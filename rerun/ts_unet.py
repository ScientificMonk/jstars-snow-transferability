"""Time series (R1, Reviewer 1.6 / 3.5): end-of-summer snow cover and snowline altitude of Nigardsbreen 2015-2026
with the End-of-Summer spatial U-Net (UNet_orig, three seeds, corrected data).

Images: the per-glacier L1C stacks (RGI 7.0 outline, outside -> 0 as in the training tiles), one date per year
(DATES, chosen from ts_candidates.json and the contact sheet; 2020-08-29 replaced by the clear 2020-08-26 because of cumulus clouds and shadows over the accumulation area; 2022-09-10 and 2025-09-07 replaced by 2022-09-03 and 2025-08-18 because of haze and small clouds visible in SWIR1). Each image is cut into 256 x 256 tiles at stride 256
from the top-left corner (as the training tiles), smaller edge tiles are centre-padded (run_unet._pad), the
input normalisation is the one the model was trained with, and the three seeds' masks are kept separately.
Snowline = snow pixels with a valid non-snow 4-neighbour (per_sample_eval.snowline);
SLA = median ArcticDEM elevation of those pixels; also the snow-covered fraction of the outline (AAR proxy).
  host : PYTHONPATH=.reproenv python3 rerun/ts_unet.py prep      -> timeseries/ts_inputs.npz (images, DEM)
  TF   : R1_DATA=fix python3 rerun/ts_unet.py predict             -> timeseries/ts_masks.npz
  host : PYTHONPATH=.reproenv python3 rerun/ts_unet.py analyse    -> timeseries/ts_sla.csv, ts_stats.json
"""
import os, sys, json, glob
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "timeseries")
L1C = "/mnt/ws_share/Prashant_mnt/snowline/data/L1C_CDSE_R1"
DEM = "/mnt/ws_share/Prashant_mnt/snowline/data/preprocessed/dems/dem_norway.tif"
DATES = ["2015-08-18", "2016-09-04", "2017-09-16", "2018-07-26", "2019-08-27", "2020-08-26",
         "2021-09-13", "2022-09-03", "2023-08-31", "2024-09-19", "2025-08-18", "2026-08-25"]
T = 256


def image_file(d):
    f = [x for sub in ("summer_2016_2025", "ts_2015_2026")
         for x in glob.glob(os.path.join(L1C, sub, f"*_Nigardsbreen_{d}_T32VLP_L1C.tif"))]
    assert len(f) == 1, (d, f)
    return f[0]


def prep():
    import rasterio
    from rasterio.warp import reproject, Resampling
    ims, valid = [], []
    for d in DATES:
        with rasterio.open(image_file(d)) as s:
            a = s.read().astype(np.float32).transpose(1, 2, 0)
            tr, crs, shape = s.transform, s.crs, s.shape
        v = np.all(np.isfinite(a) & (a != -9999), -1)
        a[~v] = 0.0
        ims.append(a); valid.append(v)
        print(d, a.shape, "valid", round(float(v.mean()), 3), flush=True)
    assert len({x.shape for x in ims}) == 1, "all dates must share the glacier grid"
    with rasterio.open(DEM) as s:
        z = np.full(shape, np.nan, np.float32)
        reproject(rasterio.band(s, 1), z, src_nodata=s.nodata, dst_nodata=np.nan, dst_transform=tr,
                  dst_crs=crs, resampling=Resampling.bilinear)
    z[(z < -1000) | (z > 1e6)] = np.nan
    np.savez_compressed(os.path.join(OUT, "ts_inputs.npz"), images=np.stack(ims), valid=np.stack(valid),
                        dem=z, dates=np.array(DATES), transform=np.array(tr)[:6])
    print("DEM finite inside outline:", float(np.isfinite(z)[valid[0]].mean()))


def tiles(H, W):
    return [(r, c) for r in range(0, H, T) for c in range(0, W, T)]


def predict_masks():
    import tensorflow as tf
    import common as C
    from run_unet import _pad, standardise
    for g in tf.config.list_physical_devices("GPU"):
        tf.config.experimental.set_memory_growth(g, True)
    z = np.load(os.path.join(OUT, "ts_inputs.npz"))
    ims = z["images"]; N, H, W, _ = ims.shape
    out = {}
    for f in sorted(glob.glob(os.path.join(C.RESULTS, "UNet_orig", "End-of-Summer_spatial_seed*.json"))):
        rec = json.load(open(f)); norm = rec["params"].get("norm", "tile")
        model = tf.keras.models.load_model(rec["model_file"], compile=False)
        prob = np.zeros((N, H, W), np.float16)
        for n in range(N):
            for r, c in tiles(H, W):
                x = ims[n, r:r + T, c:c + T]
                h, w = x.shape[:2]
                xi = standardise(x) if norm == "tile" else x.astype(np.float32)
                p = model.predict_on_batch(_pad(xi)[None])[0, ..., 0]
                t, l = (T - h) // 2, (T - w) // 2
                prob[n, r:r + h, c:c + w] = p[t:t + h, l:l + w]
        out[f"seed{rec['seed']}"] = prob
        print("predicted", os.path.basename(f), norm, flush=True)
        tf.keras.backend.clear_session()
    np.savez_compressed(os.path.join(OUT, "ts_masks.npz"), **out)


def analyse():
    import csv
    from scipy import stats
    from per_sample_eval import snowline
    z = np.load(os.path.join(OUT, "ts_inputs.npz")); m = np.load(os.path.join(OUT, "ts_masks.npz"))
    dem, valid, dates = z["dem"], z["valid"], list(z["dates"])
    seeds = sorted(m.files)
    nve = {int(r["year"]): r for r in csv.DictReader(l for l in open(os.path.join(OUT, "nve_nigardsbreen_massbalance.csv"))
                                                      if not l.startswith("#"))}
    rows = []
    for n, d in enumerate(dates):
        v = valid[n] & np.isfinite(dem)
        per = []
        for s in seeds:
            snow = (m[s][n].astype(np.float32) > 0.5) & v
            sl = snowline(snow, v)
            zz = dem[sl]
            per.append(dict(sla=float(np.median(zz)), q25=float(np.percentile(zz, 25)), q75=float(np.percentile(zz, 75)),
                            snow_frac=float(snow.sum() / v.sum()), n_sl=int(sl.sum())))
        y = int(d[:4]); b = nve.get(y)
        rows.append(dict(year=y, date=d,
                         sla_m=round(float(np.mean([p["sla"] for p in per])), 1),
                         sla_seed_sd_m=round(float(np.std([p["sla"] for p in per], ddof=1)), 1),
                         sla_q25_m=round(float(np.mean([p["q25"] for p in per])), 1),
                         sla_q75_m=round(float(np.mean([p["q75"] for p in per])), 1),
                         snow_frac=round(float(np.mean([p["snow_frac"] for p in per])), 4),
                         snow_frac_seed_sd=round(float(np.std([p["snow_frac"] for p in per], ddof=1)), 4),
                         snowline_px=int(np.mean([p["n_sl"] for p in per])),
                         bn_mwe=float(b["annual_balance_mwe"]) if b else None,
                         bs_mwe=float(b["summer_balance_mwe"]) if b else None))
        print(rows[-1], flush=True)
    with open(os.path.join(OUT, "ts_sla.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    yr = np.array([r["year"] for r in rows], float); sla = np.array([r["sla_m"] for r in rows])
    aar = np.array([r["snow_frac"] for r in rows])
    res = dict(n_years=len(rows))
    for name, x in (("sla", sla), ("snow_frac", aar)):
        ts = stats.theilslopes(x, yr); tau = stats.kendalltau(yr, x)
        res[f"{name}_theil_sen_per_yr"] = [round(float(ts[0]), 3), round(float(ts[2]), 3), round(float(ts[3]), 3)]
        res[f"{name}_mann_kendall"] = dict(tau=round(float(tau.statistic), 3), p=round(float(tau.pvalue), 3))
        k = [i for i, r in enumerate(rows) if r["bn_mwe"] is not None]
        bn = np.array([rows[i]["bn_mwe"] for i in k])
        pr, sp = stats.pearsonr(x[k], bn), stats.spearmanr(x[k], bn)
        res[f"{name}_vs_bn"] = dict(n=len(k), pearson_r=round(float(pr.statistic), 3), p=round(float(pr.pvalue), 4),
                                    spearman_rho=round(float(sp.statistic), 3), p_s=round(float(sp.pvalue), 4))
        if name == "sla":
            lr = stats.linregress(bn, x[k])
            res["sla_on_bn"] = dict(slope_m_per_mwe=round(float(lr.slope), 1), intercept_m=round(float(lr.intercept), 1),
                                    sla_at_bn0_m=round(float(lr.intercept), 1), r2=round(float(lr.rvalue ** 2), 3))
    json.dump(res, open(os.path.join(OUT, "ts_stats.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"prep": prep, "predict": predict_masks, "analyse": analyse}[sys.argv[1]]()
