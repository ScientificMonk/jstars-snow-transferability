"""Independent check of SNOMAP (no reuse of run_thresholds.py): recompute IoU of Temporal-Summer validation and test
for the selected and other thresholds directly from the bands, and give the NDSI / NIR distribution of labelled snow
and non-snow pixels per end-of-summer date (all Spatial-Summer files, i.e. every end-of-summer image).
R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/check_snomap_independent.py"""
import os, sys, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def ndsi(X):
    g, s = X[..., 1].astype(np.float64), X[..., 4].astype(np.float64)      # B3 green, B11 SWIR1
    return (g - s) / np.maximum(g + s, 1e-9)


def iou(tiles, t_ndsi, t_nir):
    tp = fp = fn = 0
    for t in tiles:
        v = t["valid"]; y = t["y"].astype(bool)
        p = (ndsi(t["X"]) > t_ndsi) & (t["X"][..., 3] > t_nir) & v
        tp += int((p & y).sum()); fp += int((p & ~y).sum()); fn += int((~p & y).sum())
    return tp / max(tp + fp + fn, 1)


stem = C.SCENARIOS[("End-of-Summer", "temporal")]
val, test = C.load_tiles(stem, "val"), C.load_tiles(stem, "test")
print("Temporal-Summer, independent recomputation (IoU):")
print(" tau_ndsi tau_nir |  val   test")
for tn, tr in ((0.93, 0.51), (0.71, 0.60), (0.80, 0.51), (0.60, 0.51), (0.40, 0.51), (0.00, 0.51)):
    print(f"   {tn:.2f}    {tr:.2f}  | {iou(val, tn, tr):.4f} {iou(test, tn, tr):.4f}")

print("\nNDSI and NIR (B8) of labelled snow / non-snow per end-of-summer date (percentiles 5, 25, 50, 75):")
acc = collections.defaultdict(lambda: {"sn": [], "ss": [], "rn": [], "rs": []})
stem = C.SCENARIOS[("End-of-Summer", "spatial")]
for sp in ("train", "val", "test"):
    for t in C.load_tiles(stem, sp):
        v = t["valid"]
        if not v.any():
            continue
        d = t["name"].split("_")[0]
        date = d[4:8] + d[2:4] + d[0:2] if len(d) == 8 else d[:8]
        y = t["y"].astype(bool)
        n = ndsi(t["X"]); r = t["X"][..., 3]
        a = acc[date]
        a["sn"].append(n[v & y]); a["ss"].append(n[v & ~y]); a["rn"].append(r[v & y]); a["rs"].append(r[v & ~y])
q = lambda x: " ".join(f"{p:5.2f}" for p in np.percentile(x, (5, 25, 50, 75))) if len(x) else "  -  "
print(" date     | snow NDSI p5 p25 p50 p75  | non-snow NDSI p5..p75     | snow NIR p5..p75          | share snow NDSI>0.93")
for date in sorted(acc):
    a = {k: np.concatenate(v) for k, v in acc[date].items()}
    print(f" {date} | {q(a['sn'])} | {q(a['ss'])} | {q(a['rn'])} | {np.mean(a['sn'] > 0.93) if len(a['sn']) else float('nan'):.2f}")
