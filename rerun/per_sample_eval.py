"""Per glacier-date sample evaluation of every saved model on the six test sets (R1: Reviewer 3.3, 3.4).

For each method, scenario and seed: per sample (all tiles of one glacier on one date) the pooled TP / FP / FN and,
snowline metrics (the SLA only for the scenarios with ArcticDEM tiles: End-of-Summer x3, All-Year mixed):
  * snowline pixels = snow pixels with a non-snow 4-neighbour inside the glacier (valid pixels only),
    for the reference mask and for the prediction;
  * distances (m) from every reference snowline pixel to the nearest predicted one and vice versa (symmetric),
    pooled per sample -> median and 90th percentile;
  * snowline altitude (SLA) = median ArcticDEM elevation of the snowline pixels -> predicted minus reference (m).
Writes rerun/<results dir>_persample/<method>_<group>_<scenario>_seed<k>.json.
  host : R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/per_sample_eval.py classical   (thresholds, K-means, SVM, RF, GB)
  TF   : R1_DATA=fix python3 rerun/per_sample_eval.py unet       (docker: saves the predicted masks, no scipy there)
  host : R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/per_sample_eval.py unet_eval   (metrics from those masks)
"""
import os, sys, json, glob, re
import numpy as np, h5py
try:
    from scipy.ndimage import distance_transform_edt, binary_erosion
except ImportError:                     # TF container: only the U-Net prediction step runs there
    distance_transform_edt = binary_erosion = None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

SCEN = [k for k in C.SCENARIOS if k[0] != "Folds"]
if os.environ.get("PERSAMPLE_ONLY"):            # e.g. "All-Year:spatial,All-Year:temporal"
    SCEN = [k for k in SCEN if f"{k[0]}:{k[1]}" in os.environ["PERSAMPLE_ONLY"].split(",")]
OUT = C.RESULTS + "_persample"
TOPO_STEMS = {"Spatial_norway", "Temporal_norway", "Mixed_norway", "annual_mixed"}
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)


def sample_of(name):
    base = name.rsplit("_tile_", 1)[0]
    head, gl = base.split("_norway_", 1)
    d = head.split("_")[0]
    date = d[:8] if (len(d) > 8 and d[8] == "T") else d[4:8] + d[2:4] + d[0:2]
    g = re.sub(r"_RGI.*", "", gl).lower()
    g = re.sub(r"[^a-z]", "", g.encode("ascii", "ignore").decode() if g.isascii() else g)
    return base, date, g[:8]


def elevation(stem, tiles):
    if stem not in TOPO_STEMS:
        return None
    out = {}
    with h5py.File(os.path.join(C.DATA, f"{stem}_test.hdf5"), "r") as f, \
            h5py.File(os.path.join(C.DATA_TOPO, f"{stem}_topo_test.hdf5"), "r") as t:
        for tl in tiles:
            a = f[tl["key"]].attrs
            out[tl["key"]] = C._crop(np.asarray(t[tl["key"]]["topo"])[..., 0],
                                     int(a["pad_height"]), int(a["pad_width"]), int(a["height"]), int(a["width"]))
    return out


def snowline(mask, valid):
    """snow pixels (inside the glacier) with at least one valid non-snow 4-neighbour"""
    nonsnow_valid = valid & ~mask
    near_nonsnow = ~binary_erosion(~nonsnow_valid, CROSS, border_value=1)   # = dilation of the valid non-snow pixels
    return mask & valid & near_nonsnow


def evaluate(tiles, preds, elev):
    """-> list of per-sample dicts."""
    S = {}
    for tl, p in zip(tiles, preds):
        base, date, gl = sample_of(tl["name"])
        y, v = tl["y"].astype(bool), tl["valid"]
        p = p.astype(bool) & v
        e = S.setdefault(base, dict(sample=base, date=date, glacier=gl, c=[0, 0, 0], d=[], z_ref=[], z_pred=[]))
        e["c"][0] += int((y & p).sum()); e["c"][1] += int((~y & p & v).sum()); e["c"][2] += int((y & ~p).sum())
        if not v.any():
            continue
        lr, lp = snowline(y & v, v), snowline(p, v)
        if lr.any() and lp.any():
            e["d"] += list(distance_transform_edt(~lp)[lr] * 10) + list(distance_transform_edt(~lr)[lp] * 10)
        if elev is None:                        # no ArcticDEM tiles for the All-Year spatial/temporal tiling
            continue
        z = elev[tl["key"]]
        e["z_ref"] += list(z[lr]); e["z_pred"] += list(z[lp])
    out = []
    for e in S.values():
        r = dict(sample=e["sample"], date=e["date"], glacier=e["glacier"], c=e["c"])
        if e["d"]:
            r["dist_median_m"] = float(np.median(e["d"])); r["dist_p90_m"] = float(np.percentile(e["d"], 90))
        if e["z_ref"] and e["z_pred"]:
            r["sla_ref_m"] = float(np.median(e["z_ref"])); r["sla_pred_m"] = float(np.median(e["z_pred"]))
        out.append(r)
    return out


def save(method, g, s, seed, rows):
    os.makedirs(OUT, exist_ok=True)
    json.dump(rows, open(os.path.join(OUT, f"{method}_{g}_{s}_seed{seed}.json"), "w"))
    print(method, g, s, seed, len(rows), "samples", flush=True)


def results(method, g, s):
    return sorted(glob.glob(os.path.join(C.RESULTS, method, f"{g}_{s}_seed*.json")))


def classical():
    import joblib
    from run_thresholds import _ndsi
    for g, s in SCEN:
        stem = C.SCENARIOS[(g, s)]
        te = C.load_tiles(stem, "test"); elev = elevation(stem, te)
        only = os.environ.get("R1_PS_METHODS")                 # e.g. R1_PS_METHODS=SNOMAP re-scores one method only
        for m in ("NIR", "SNOMAP", "KMeans", "SVM", "RandomForest", "GradientBoosting"):
            if only and m not in only.split(","):
                continue
            for f in results(m, g, s):
                rec = json.load(open(f)); prm = rec["params"]
                if m == "NIR":
                    fn = lambda X, t=prm["tau_nir"]: X[:, C.B8] > t
                elif m == "SNOMAP":
                    fn = lambda X, a=prm["tau_ndsi"], t=prm["tau_nir"]: (_ndsi(X) > a) & (X[:, C.B8] > t)
                elif m == "KMeans":
                    k = rec["per_k"][str(prm["K"])]; cen = np.array(k["centroids"]); sc = np.array(k["snow_clusters"])
                    fn = lambda X, cen=cen, sc=sc: np.isin(((X[:, None, :] - cen[None]) ** 2).sum(-1).argmin(1), sc)
                else:
                    mod = joblib.load(rec["model_file"])
                    fn = lambda X, mod=mod: np.concatenate([mod.predict(X[i:i + 200000]) for i in range(0, len(X), 200000)]).astype(bool)

                def one(tl, fn=fn):
                    p = np.zeros(tl["y"].shape, bool)
                    if tl["valid"].any():
                        p[tl["valid"]] = fn(tl["X"][tl["valid"]][:, :6])
                    return p
                if m in ("SVM", "GradientBoosting"):       # single-threaded predict: tile-parallel processes
                    from joblib import Parallel, delayed
                    preds = Parallel(n_jobs=int(os.environ.get("RERUN_JOBS", "12")))(delayed(one)(tl) for tl in te)
                else:                                     # RF predicts multi-threaded itself
                    if m == "RandomForest":
                        mod.set_params(n_jobs=int(os.environ.get("RERUN_JOBS", "12")))
                    preds = [one(tl) for tl in te]
                save(m, g, s, rec["seed"], evaluate(te, preds, elev))


def unet():
    import tensorflow as tf
    from run_unet import arrays, predict
    for gpu in tf.config.list_physical_devices("GPU"):
        tf.config.experimental.set_memory_growth(gpu, True)
    os.makedirs(OUT, exist_ok=True)
    for g, s in SCEN:
        stem = C.SCENARIOS[(g, s)]
        te = C.load_tiles(stem, "test")             # tiles smaller than 256 px are centre-padded by arrays()
        for m in ("UNet_orig", "UNet_snownn"):
            for f in results(m, g, s):
                rec = json.load(open(f))
                X, y, v = arrays(te, rec["params"].get("norm", "tile"))
                model = tf.keras.models.load_model(rec["model_file"], compile=False)
                p = predict(model, X) > 0.5
                np.savez_compressed(os.path.join(OUT, f"{m}_{g}_{s}_seed{rec['seed']}_masks.npz"),
                                    masks=np.packbits(p, axis=-1), keys=np.array([tl["key"] for tl in te]))
                print("masks", m, g, s, rec["seed"], flush=True)
                tf.keras.backend.clear_session()


def unet_eval():
    for g, s in SCEN:
        stem = C.SCENARIOS[(g, s)]
        te = None
        for fn in sorted(glob.glob(os.path.join(OUT, f"UNet*_{g}_{s}_seed*_masks.npz"))):
            if te is None:
                te = C.load_tiles(stem, "test"); elev = elevation(stem, te)
            z = np.load(fn)
            assert list(z["keys"]) == [tl["key"] for tl in te], fn
            P = np.unpackbits(z["masks"], axis=-1)[..., :256].astype(bool)
            p = []
            for tl, q in zip(te, P):                  # undo the centre padding of run_unet._pad
                h, w = tl["y"].shape; t, l = (256 - h) // 2, (256 - w) // 2
                p.append(q[t:t + h, l:l + w])
            m, seed = os.path.basename(fn).split(f"_{g}_")[0], int(fn.split("_seed")[1].split("_")[0])
            save(m, g, s, seed, evaluate(te, p, elev))


if __name__ == "__main__":
    {"classical": classical, "unet": unet, "unet_eval": unet_eval}[sys.argv[1]]()
