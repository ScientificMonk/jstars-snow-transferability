"""Shared pieces of the R1 re-run: scenario table, tile loading, pooled metrics, result files.

One protocol for all seven methods (see rerun/PROTOCOL.md):
  * data      = the six HDF5 splits reported in the paper, unchanged;
  * tile crop = the same crop the original code used (centre 256x256 of the 512x512 End-of-Summer
                tiles; the 256x256 All-Year tiles as they are);
  * valid     = pixels whose six bands are not all zero (padding / outside the image). Every method
                predicts "no snow" on invalid pixels, so all methods are scored on identical pixels;
  * metrics   = TP / FP / FN pooled over all test pixels (one confusion matrix per scenario).
"""
from __future__ import annotations
import os, json, time, socket, subprocess, platform
import numpy as np
import h5py

HERE = os.path.dirname(os.path.abspath(__file__))
# R1_DATA=fix: the radiometrically corrected tiles (rerun/build_fix.py: every tile rebuilt from the L1C product
# as (DN - 1000) / 10000), with their own results and model folders. Default = the data as published.
DATA_VERSION = os.environ.get("R1_DATA", "orig")
DATA = {"orig": "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway",
        "fix": "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway_R1fix"}[DATA_VERSION]
MODELS = {"orig": "/mnt/ws_share/Prashant_mnt/snowline/R1_rerun_models",          # big files: outside git
          "fix": "/mnt/ws_share/Prashant_mnt/snowline/R1_rerun_models_fix"}[DATA_VERSION]
RESULTS = os.path.join(HERE, {"orig": "results", "fix": "results_fix"}[DATA_VERSION])   # small JSON: in git

SCENARIOS = {  # (group, scenario) -> HDF5 stem   (paper Table II / repo config/paths.yaml)
    ("End-of-Summer", "spatial"): "Spatial_norway",
    ("End-of-Summer", "temporal"): "Temporal_norway",
    ("End-of-Summer", "mixed"): "Mixed_norway",
    ("All-Year", "spatial"): "annual_spatial",
    ("All-Year", "temporal"): "annual_temporal",
    ("All-Year", "mixed"): "annual_mixed",
}
B2, B3, B4, B8, B11, B12 = range(6)          # band order in the stacks
SNOW_CHANNEL = 1                             # labels[..., 1] == 1 -> snow


def scenario_keys(arg):
    """'all' or e.g. 'All-Year/spatial,End-of-Summer/mixed' -> list of (group, scenario)."""
    if arg in (None, "", "all"):
        return [k for k in SCENARIOS if k[0] != "Folds"]
    if arg in ("folds", "LOGO", "LOYO"):
        return [k for k in FOLD_KEYS if arg == "folds" or k[1].startswith(arg)]
    out = []
    for s in arg.split(","):
        g, n = s.split("/")
        out.append((g, n))
    return out


def _crop(arr, ph, pw, h, w):
    """Exact copy of the original crop policy (snow_rf_xgb_svc_11112025.ipynb)."""
    H, W = arr.shape[:2]
    if (H, W) == (256, 256):                                # 'fit_no_padding'
        he, we = min(h, H), min(w, W)
        y0 = int(np.clip(ph, 0, H - he)); x0 = int(np.clip(pw, 0, W - we))
        return arr[y0:y0 + he, x0:x0 + we]
    out = np.zeros((h, w) + arr.shape[2:], dtype=arr.dtype)  # 'allow_padding'
    y1, x1 = min(ph + h, H), min(pw + w, W)
    oh, ow = max(0, y1 - ph), max(0, x1 - pw)
    if oh > 0 and ow > 0:
        out[:oh, :ow] = arr[ph:y1, pw:x1]
    return out


# Topographic input variants (paper Sec. V-B), selected with the environment variable R1_FEATURES:
#   optical (default) = 6 bands; dem = 6 bands + ArcticDEM elevation; demslope = + slope.
# The extra channels come from data_Norway_topo/{stem}_topo_{split}.hdf5 (rerun/build_topo.py) and are
# scaled to the range of the reflectances: elevation in km (m / 1000), slope as degrees / 90.
DATA_TOPO = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway_topo"
FEATURES = os.environ.get("R1_FEATURES", "optical")
N_TOPO = {"optical": 0, "dem": 1, "demslope": 2}[FEATURES]
METHOD_SUFFIX = {"optical": "", "dem": "+DEM", "demslope": "+DEMSLP"}[FEATURES]
TOPO_SCALE = np.array([1e-3, 1 / 90], dtype=np.float32)

# R1 radiometric check (rerun/check_offset_2022.py): the 2022-08-31 images were converted as DN/1e4 without the
# processing-baseline offset (DN - 1000) that applies to products from 2022-01-25 on, so all six bands are
# +0.100 too high. R1_FIX_OFFSET=1 subtracts 0.1 from those tiles (valid pixels, clipped at 1e-4 so they stay
# valid); results then carry the method suffix "+fix". Default off = data as published.
FIX_OFFSET = os.environ.get("R1_FIX_OFFSET", "0") == "1"
OFFSET_DATES = ("31082022_", "20220831T")
METHOD_SUFFIX += "+fix" if FIX_OFFSET else ""


# Samples removed from every split (R1). Nigardsbreen 2021-08-28 on T32VMP: the 28 Aug acquisition (orbit
# R051) has no data over Nigardsbreen on either tile (CDSE QA: no_data_over_glacier, 0 valid pixels), and its
# label is a pixel-identical copy of the 2021-08-26 T32VLP label (IoU 1.000). Kept, it adds ~154 000 snow
# pixels on no-data to the test sets of End-of-Summer spatial, All-Year spatial and All-Year temporal (missed by
# every method) and 12 empty tiles labelled snow to the End-of-Summer temporal training set.
EXCLUDE_SAMPLES = ("28082021_T32VMP_norway_Nigardsbreen", "20210828T104619_T32VMP_norway_Nigardsbreen")


# ---- Leave-one-glacier-out / leave-one-year-out folds (R1, Reviewers 1.5 and 3.2) ---------------------------
# All End-of-Summer samples (the three Mixed_norway splits pooled) are re-partitioned. Test = one glacier group
# (LOGO) or one year (LOYO); validation = 15 % of the remaining glacier-date samples (fixed seed, whole samples, so
# tiles of one acquisition never straddle train and val); train = the rest. Scenario keys: ("Folds", "LOGO-<group>")
# and ("Folds", "LOYO-<year>"), so every runner (thresholds, K-means, classifiers, U-Net) runs on them unchanged.
FOLD_SOURCE, FOLD_VAL_FRACTION, FOLD_SEED = "Mixed_norway", 0.15, 2026
GLACIER_GROUPS = ["Nigardsbreen", "Tunsbergdalsbreen", "Austerdalsbreen", "Austdalsbreen", "Holaabreen", "Jotunheimen-small"]
FOLD_YEARS = ["2017", "2018", "2019", "2020", "2021", "2022"]
for _g in GLACIER_GROUPS:
    SCENARIOS[("Folds", f"LOGO-{_g}")] = f"fold:glacier:{_g}"
for _y in FOLD_YEARS:
    SCENARIOS[("Folds", f"LOYO-{_y}")] = f"fold:year:{_y}"
FOLD_KEYS = [("Folds", f"LOGO-{g}") for g in GLACIER_GROUPS] + [("Folds", f"LOYO-{y}") for y in FOLD_YEARS]


def sample_meta(name):
    """'26082021_T32VLP_norway_Nigardsbreen_tile_0_3' -> (sample id, glacier group, year)."""
    head, rest = name.split("_norway_", 1)
    glacier = rest.split("_tile_")[0]
    year = head[4:8]
    g = glacier
    if g.startswith("Hol"):
        g = "Holaabreen"                         # Holaabreen A/B/C
    elif g not in GLACIER_GROUPS:
        g = "Jotunheimen-small"                  # Memurubreen (all parts), Juvfonne, Hellstugubreen
    return f"{head.split('_')[0]}_{glacier}", g, year


_FOLD_CACHE = {}


def _fold_tiles(stem, split, n_features):
    _, kind, value = stem.split(":")
    if "pool" not in _FOLD_CACHE:
        _FOLD_CACHE["pool"] = sum((load_tiles(FOLD_SOURCE, s, n_features) for s in ("train", "val", "test")), [])
    pool = _FOLD_CACHE["pool"]
    meta = [sample_meta(t["name"]) for t in pool]
    is_test = [(m[1] if kind == "glacier" else m[2]) == value for m in meta]
    rest = sorted({m[0] for m, te in zip(meta, is_test) if not te})
    rng = np.random.default_rng(FOLD_SEED)
    val_ids = set(rng.choice(rest, size=max(1, round(FOLD_VAL_FRACTION * len(rest))), replace=False).tolist())
    which = ["test" if te else ("val" if m[0] in val_ids else "train") for m, te in zip(meta, is_test)]
    return [t for t, w in zip(pool, which) if w == split]


def load_tiles(stem, split, n_features=6):
    """-> list of dict(name, X[h,w,6(+topo)] float32, y[h,w] uint8, valid[h,w] bool)."""
    if stem.startswith("fold:"):
        return _fold_tiles(stem, split, n_features)
    path = os.path.join(DATA, f"{stem}_{split}.hdf5")
    tiles = []
    ftopo = h5py.File(os.path.join(DATA_TOPO, f"{stem}_topo_{split}.hdf5"), "r") if N_TOPO else None
    with h5py.File(path, "r") as f:
        for k in f.keys():
            g = f[k]
            a = g.attrs
            if str(a.get("patch_name", k)).startswith(EXCLUDE_SAMPLES):
                continue
            ph, pw, h, w = int(a["pad_height"]), int(a["pad_width"]), int(a["height"]), int(a["width"])
            X = _crop(np.asarray(g["features"])[..., :n_features], ph, pw, h, w).astype(np.float32)
            valid = ~np.all(X == 0, axis=-1)            # from the six bands only
            if FIX_OFFSET and str(a.get("patch_name", k)).startswith(OFFSET_DATES):
                X[valid] = np.maximum(X[valid] - 0.1, 1e-4)
            if N_TOPO:
                topo = np.asarray(ftopo[k]["topo"])[..., :N_TOPO] * TOPO_SCALE[:N_TOPO]
                X = np.concatenate([X, _crop(topo, ph, pw, h, w).astype(np.float32)], axis=-1)
            L = np.asarray(g["labels"])
            y = _crop(L[..., SNOW_CHANNEL] if L.ndim == 3 else L, ph, pw, h, w).astype(np.uint8)
            tiles.append(dict(name=str(a.get("patch_name", k)), key=k, X=X, y=(y > 0).astype(np.uint8), valid=valid))
    if ftopo is not None:
        ftopo.close()
    return tiles


def data_fingerprint(stem):
    if stem.startswith("fold:"):
        return dict(fold=stem, source=data_fingerprint(FOLD_SOURCE), val_fraction=FOLD_VAL_FRACTION, seed=FOLD_SEED)
    out = {}
    for s in ("train", "val", "test"):
        ps = [os.path.join(DATA, f"{stem}_{s}.hdf5")]
        if N_TOPO:
            ps.append(os.path.join(DATA_TOPO, f"{stem}_topo_{s}.hdf5"))
        out[s] = [dict(file=os.path.basename(p), bytes=os.stat(p).st_size,
                       mtime=time.strftime("%Y-%m-%d %H:%M", time.localtime(os.stat(p).st_mtime))) for p in ps]
        if not N_TOPO:
            out[s] = out[s][0]
    return out


def counts(y, p):
    y = y.astype(bool).ravel(); p = p.astype(bool).ravel()
    tp = int(np.sum(y & p)); fp = int(np.sum(~y & p)); fn = int(np.sum(y & ~p))
    return np.array([tp, fp, fn, y.size - tp - fp - fn], dtype=np.int64)


def metrics(c):
    tp, fp, fn, tn = (int(v) for v in c)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    iou = tp / (tp + fp + fn) if tp + fp + fn else 0.0
    return dict(iou=iou, precision=prec, recall=rec, f1=f1, tp=tp, fp=fp, fn=fn, tn=tn)


def score_tiles(tiles, predict):
    """predict(X_valid_pixels[N,6]) -> bool[N].  Invalid pixels are 'no snow'. Pooled metrics."""
    c = np.zeros(4, dtype=np.int64)
    for t in tiles:
        p = np.zeros(t["y"].shape, dtype=bool)
        v = t["valid"]
        if v.any():
            p[v] = predict(t["X"][v])
        c += counts(t["y"], p)
    return metrics(c)


def sample_pixels(tiles, per_tile, rng):
    """Random valid pixels per tile (original code: 1100 per tile)."""
    Xs, ys = [], []
    for t in tiles:
        idx = np.flatnonzero(t["valid"].ravel())
        if idx.size == 0:
            continue
        k = min(per_tile, idx.size)
        sel = rng.choice(idx, size=k, replace=False)
        Xs.append(t["X"].reshape(-1, t["X"].shape[-1])[sel]); ys.append(t["y"].ravel()[sel])
    return np.concatenate(Xs), np.concatenate(ys)


def label_audit(tiles):
    n_snow_invalid = sum(int(((t["y"] > 0) & ~t["valid"]).sum()) for t in tiles)
    return dict(tiles=len(tiles), pixels=int(sum(t["y"].size for t in tiles)),
                valid_pixels=int(sum(t["valid"].sum() for t in tiles)),
                snow_pixels=int(sum(t["y"].sum() for t in tiles)), snow_on_invalid_pixels=n_snow_invalid)


def _git_rev():
    try:
        return subprocess.check_output(["git", "-c", f"safe.directory={os.path.dirname(HERE)}", "-C", HERE,
                                        "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return None


def save_result(method, group, scenario, seed, payload):
    method = method + METHOD_SUFFIX
    os.makedirs(os.path.join(RESULTS, method), exist_ok=True)
    rec = dict(method=method, group=group, scenario=scenario, seed=seed, features=FEATURES,
               excluded_samples=list(EXCLUDE_SAMPLES), data_version=DATA_VERSION,
               dataset=SCENARIOS[(group, scenario)], data=data_fingerprint(SCENARIOS[(group, scenario)]),
               code_commit=_git_rev(), host=socket.gethostname(), python=platform.python_version(),
               finished=time.strftime("%Y-%m-%d %H:%M:%S"), **payload)
    fn = os.path.join(RESULTS, method, f"{group}_{scenario}_seed{seed}.json")
    with open(fn, "w") as f:
        json.dump(rec, f, indent=2, default=float)
    t = rec.get("test", {})
    print(f"[{method}] {group}/{scenario} seed={seed}  test IoU={t.get('iou', float('nan')):.4f} "
          f"P={t.get('precision', float('nan')):.4f} R={t.get('recall', float('nan')):.4f} -> {fn}", flush=True)
    return fn
