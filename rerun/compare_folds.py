"""Leave-one-glacier-out / leave-one-year-out summary -> rerun/RERUN_FOLDS.md / .csv"""
import os, sys, json, csv
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
M = ["NIR", "SNOMAP", "KMeans", "SVM", "RandomForest", "GradientBoosting", "UNet_orig"]
rows, L = [], ["# Leave-one-out folds (End-of-Summer, test IoU, pooled)\n"]
for kind in ("LOGO", "LOYO"):
    keys = [k for k in C.FOLD_KEYS if k[1].startswith(kind)]
    L += [f"\n## {kind}\n", "| fold | " + " | ".join(M) + " | best |", "|---" * (len(M) + 2) + "|"]
    tab = {}
    for g, s in keys:
        r = {}
        for m in M:
            f = os.path.join(C.RESULTS, m, f"{g}_{s}_seed0.json")
            if os.path.exists(f):
                r[m] = json.load(open(f))["test"]["iou"]
        tab[s] = r
        best = max(r, key=r.get) if r else "-"
        L.append(f"| {s} | " + " | ".join(f"{r[m]:.4f}" if m in r else "-" for m in M) + f" | {best} |")
        for m in r:
            rows.append(dict(kind=kind, fold=s, method=m, iou=r[m]))
    for lab, fn in (("mean", np.mean), ("min", np.min), ("max", np.max)):
        L.append(f"| **{lab}** | " + " | ".join(f"{fn([tab[s][m] for s in tab if m in tab[s]]):.4f}" for m in M) + " | |")
    wins = sum(max(tab[s], key=tab[s].get) == "UNet_orig" for s in tab)
    d = [tab[s]["UNet_orig"] - max(v for k, v in tab[s].items() if k != "UNet_orig") for s in tab]
    L.append(f"\nU-Net best in {wins}/{len(tab)} folds; margin over best other method: mean {np.mean(d)*100:+.1f}, "
             f"min {np.min(d)*100:+.1f}, max {np.max(d)*100:+.1f} IoU points.")
open(os.path.join(C.HERE, "RERUN_FOLDS.md"), "w").write("\n".join(L) + "\n")
with open(os.path.join(C.HERE, "RERUN_FOLDS.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["kind", "fold", "method", "iou"]); w.writeheader(); w.writerows(rows)
print("\n".join(L))
