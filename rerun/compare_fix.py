"""Original-data (results/) vs radiometrically corrected data (results_fix/): test IoU per method and scenario
(mean over seeds), scenarios, topographic variants and folds. -> rerun/RERUN_FIX_COMPARE.md / .csv
python3 rerun/compare_fix.py"""
import os, glob, json, csv
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
METHODS = ["NIR", "SNOMAP", "KMeans", "SVM", "RandomForest", "GradientBoosting", "UNet_orig", "UNet_snownn",
           "UNet_orig_raw", "SVM+DEM", "RandomForest+DEM", "GradientBoosting+DEM", "UNet_orig+DEM",
           "SVM+DEMSLP", "RandomForest+DEMSLP", "GradientBoosting+DEMSLP", "UNet_orig+DEMSLP"]


def load(root):
    out = {}
    for f in glob.glob(os.path.join(HERE, root, "*", "*.json")):
        r = json.load(open(f))
        out.setdefault((r["method"], f"{r['group']}/{r['scenario']}"), []).append(r["test"])
    return {k: {m: float(np.mean([t[m] for t in v])) for m in ("iou", "precision", "recall", "f1")} | {"n": len(v),
            "sd": float(np.std([t["iou"] for t in v])) if len(v) > 1 else None} for k, v in out.items()}


old, new = load("results"), load("results_fix")
scen = sorted({s for _, s in new}, key=lambda s: (s.startswith("Folds"), s))
rows, L = [], ["# Original vs corrected data: test IoU (mean over seeds)", "",
               "| method | scenario | original | corrected | change (points) | seeds |", "|---|---|---|---|---|---|"]
for m in METHODS:
    for s in scen:
        n = new.get((m, s))
        if not n:
            continue
        o = old.get((m, s))
        d = (n["iou"] - o["iou"]) * 100 if o else None
        rows.append(dict(method=m, scenario=s, iou_orig=o["iou"] if o else None, iou_fix=n["iou"], sd_fix=n["sd"],
                         precision_fix=n["precision"], recall_fix=n["recall"], f1_fix=n["f1"], seeds=n["n"]))
        L.append(f"| {m} | {s} | {o['iou']:.4f} | {n['iou']:.4f}" if o else f"| {m} | {s} | - | {n['iou']:.4f}")
        L[-1] += f" | {d:+.1f} | {n['n']} |" if d is not None else f" | - | {n['n']} |"
open(os.path.join(HERE, "RERUN_FIX_COMPARE.md"), "w").write("\n".join(L) + "\n")
with open(os.path.join(HERE, "RERUN_FIX_COMPARE.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("\n".join(L))
