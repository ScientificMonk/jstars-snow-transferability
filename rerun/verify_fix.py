"""Verify data_Norway_R1fix against data_Norway, tile by tile, for all 18 files:
  * same keys, attributes and labels; same glacier mask (pixels with all six bands 0);
  * corrected values inside the mask are finite and > 0;
  * per band, original = a * corrected + b, summarised per (dataset, date, S2 tile) -> what was changed; the original
    conversion was (a = 1, b = 0: correct; a = 1, b = 0.1: offset missing; a != 1: scaled).
Writes rerun/fix_build/verify_fix.json and .md.   PYTHONPATH=.reproenv python3 rerun/verify_fix.py"""
import os, json
import numpy as np, h5py

SRC = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway"
DST = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway_R1fix"
HERE = os.path.dirname(os.path.abspath(__file__))
STEMS = ["Spatial_norway", "Temporal_norway", "Mixed_norway", "annual_spatial", "annual_temporal", "annual_mixed"]


def ymd(head):
    d = head.split("_")[0]
    return d[:8] if (len(d) > 8 and d[8] == "T") else d[4:8] + d[2:4] + d[0:2]


problems, groups, nonfinite_orig = [], {}, {}
for st in STEMS:
    for sp in ("train", "val", "test"):
        fn = f"{st}_{sp}.hdf5"
        with h5py.File(os.path.join(SRC, fn), "r") as a, h5py.File(os.path.join(DST, fn), "r") as b:
            if set(a) != set(b):
                problems.append(f"{fn}: key sets differ")
            for k in a:
                ga, gb = a[k], b[k]
                if dict(ga.attrs) != dict(gb.attrs):
                    problems.append(f"{fn}/{k}: attrs differ")
                if not np.array_equal(np.asarray(ga["labels"]), np.asarray(gb["labels"])):
                    problems.append(f"{fn}/{k}: labels differ")
                o = np.asarray(ga["features"])[..., :6].astype(np.float64)
                n = np.asarray(gb["features"])[..., :6].astype(np.float64)
                mo, mn = (o != 0).any(-1), (n != 0).any(-1)
                if not np.array_equal(mo, mn):
                    problems.append(f"{fn}/{k}: mask differs ({int((mo != mn).sum())} px)")
                if mo.any() and (not np.isfinite(n[mo]).all() or (n[mo] <= 0).all(-1).any()):
                    problems.append(f"{fn}/{k}: invalid corrected values in mask")
                if mo.sum() < 200:
                    continue
                name = str(ga.attrs.get("patch_name", k)); head = name.split("_norway_")[0]
                key = f"{st}|{ymd(head)}|{head.split('_')[1]}"
                fin = mo & np.isfinite(o).all(-1) & np.isfinite(n).all(-1)
                if (mo & ~np.isfinite(o).all(-1)).any():
                    nonfinite_orig[key] = nonfinite_orig.get(key, 0) + int((mo & ~np.isfinite(o).all(-1)).sum())
                if fin.sum() < 200:
                    continue
                try:
                    fits = [np.polyfit(n[..., i][fin], o[..., i][fin], 1) for i in range(6)]
                except np.linalg.LinAlgError:
                    problems.append(f"{fn}/{k}: fit failed"); continue
                groups.setdefault(key, []).append(fits)
out = {}
for key, L in sorted(groups.items()):
    F = np.array(L)
    a, b = np.median(F[:, :, 0], 0), np.median(F[:, :, 1], 0)
    if np.all(np.abs(a - 1) < 0.02) and np.all(np.abs(b) < 0.01):
        kind = "unchanged (correct)"
    elif np.all(np.abs(a - 1) < 0.02) and np.all(np.abs(b - 0.1) < 0.01):
        kind = "corrected: offset (+0.1) removed"
    else:
        kind = "corrected: rescaled"
    out[key] = dict(tiles=len(L), a=a.round(3).tolist(), b=b.round(3).tolist(), kind=kind)
json.dump(dict(problems=problems, groups=out), open(os.path.join(HERE, "fix_build", "verify_fix.json"), "w"), indent=1)
L = ["# Radiometric fix: original vs corrected tiles", "", f"Problems: {len(problems)}", ""]
L += [f"* {p}" for p in problems[:50]]
L += ["", "| dataset | date | S2 tile | tiles | original conversion | a (B2 B3 B4 B8 B11 B12) | b |", "|---|---|---|---|---|---|---|"]
for key, v in out.items():
    st, d, t = key.split("|")
    L.append(f"| {st} | {d} | {t} | {v['tiles']} | {v['kind']} | {' '.join(map(str, v['a']))} | {' '.join(map(str, v['b']))} |")
open(os.path.join(HERE, "fix_build", "verify_fix.md"), "w").write("\n".join(L) + "\n")
from collections import Counter
print("problems:", len(problems)); print("\n".join(problems[:20]))
print(Counter((k.split("|")[0], v["kind"]) for k, v in out.items()))
