"""Summaries from the per-sample evaluation (per_sample_eval.py) -> rerun/RERUN_PERSAMPLE.md / .json
  * IoU with a 95 % group-bootstrap CI (1000 resamples; groups = glaciers in the spatial splits, glacier-date
    samples otherwise; U-Net: the IoU of each resample is the mean over the three seeds);
  * paired bootstrap of the IoU difference U-Net minus the best other method (by point IoU) in each scenario:
    95 % CI and the share of resamples with a positive difference;
  * snowline distance (median over samples of the per-sample median and 90th percentile, m) and snowline altitude
    difference predicted - reference (median, and median absolute value, m) for the scenarios with elevation;
  * All-Year temporal: IoU on winter (Nov-Apr) and summer (Jul-Sep) dates separately.
R1_DATA=fix python3 rerun/persample_summary.py"""
import os, sys, glob, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

D = C.RESULTS + "_persample"
SCEN = [k for k in C.SCENARIOS if k[0] != "Folds"]
METHODS = ["NIR", "SNOMAP", "KMeans", "SVM", "RandomForest", "GradientBoosting", "UNet"]
B, rng = 1000, np.random.default_rng(2026)


def runs(m, g, s):
    pats = ["UNet_snownn", "UNet_orig"] if m == "UNet" else [m]
    for p in pats:          # All-Year spatial/temporal: snow_nn configuration (the table value), else original
        fs = sorted(glob.glob(os.path.join(D, f"{p}_{g}_{s}_seed*.json")))
        if m == "UNet" and p == "UNet_snownn" and (g, s) not in (("All-Year", "spatial"), ("All-Year", "temporal")):
            continue
        if fs:
            return [json.load(open(f)) for f in fs]
    return []


def iou(c):
    tp, fp, fn = c[..., 0], c[..., 1], c[..., 2]
    return tp / np.maximum(tp + fp + fn, 1)


out, L = {}, ["# Per-sample results (corrected data)", ""]
for g, s in SCEN:
    R = {m: runs(m, g, s) for m in METHODS}
    R = {m: r for m, r in R.items() if r}
    if not R:
        continue
    samples = [x["sample"] for x in next(iter(R.values()))[0]]
    key = "glacier" if s == "spatial" else "sample"
    grp_of = {x["sample"]: x[key] for x in next(iter(R.values()))[0]}
    groups = sorted(set(grp_of.values())); gi = {gname: i for i, gname in enumerate(groups)}
    # counts[method] -> seeds x groups x 3
    cnt = {}
    for m, rr in R.items():
        arr = np.zeros((len(rr), len(groups), 3))
        for si, run in enumerate(rr):
            for x in run:
                arr[si, gi[grp_of[x["sample"]]]] += x["c"]
        cnt[m] = arr
    idx = rng.integers(0, len(groups), size=(B, len(groups)))
    boot = {m: np.mean([iou(a[si][idx].sum(1)) for si in range(len(a))], 0) for m, a in cnt.items()}   # B
    point = {m: float(np.mean([iou(a[si].sum(0)) for si in range(len(a))])) for m, a in cnt.items()}
    sc = {}
    for m in cnt:
        sc[m] = dict(iou=point[m], ci=[float(np.percentile(boot[m], 2.5)), float(np.percentile(boot[m], 97.5))])
    if "UNet" in cnt:
        best = max((m for m in cnt if m != "UNet"), key=lambda m: point[m])
        d = boot["UNet"] - boot[best]
        sc["margin"] = dict(vs=best, diff=point["UNet"] - point[best],
                            ci=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))], p_pos=float((d > 0).mean()))
    # snowline metrics
    for m, rr in R.items():
        X = [x for run in rr for x in run if "dist_median_m" in x]
        Z = [x["sla_pred_m"] - x["sla_ref_m"] for run in rr for x in run if "sla_ref_m" in x]
        if X:
            sc[m]["dist_median_m"] = float(np.median([x["dist_median_m"] for x in X]))
            sc[m]["dist_p90_m"] = float(np.median([x["dist_p90_m"] for x in X]))
        if Z:
            sc[m]["sla_bias_m"] = float(np.median(Z)); sc[m]["sla_abs_m"] = float(np.median(np.abs(Z)))
    # season split (All-Year temporal)
    if (g, s) == ("All-Year", "temporal"):
        for m, rr in R.items():
            for name, months in (("winter", (11, 12, 1, 2, 3, 4)), ("summer", (7, 8, 9))):
                v = [iou(np.sum([x["c"] for x in run if int(x["date"][4:6]) in months], 0)) for run in rr]
                sc[m][f"iou_{name}"] = float(np.mean(v))
    out[f"{g}/{s}"] = dict(groups=len(groups), group_by=key, methods=sc)
    L += [f"## {g}/{s}  ({len(groups)} {key} groups)", "",
          "| method | IoU [95% CI] | snowline dist. median / p90 (m) | SLA bias / abs (m) |" +
          (" winter IoU | summer IoU |" if (g, s) == ("All-Year", "temporal") else ""),
          "|---|---|---|---|" + ("---|---|" if (g, s) == ("All-Year", "temporal") else "")]
    for m in METHODS:
        if m not in sc:
            continue
        v = sc[m]
        row = f"| {m} | {v['iou']:.4f} [{v['ci'][0]:.3f}, {v['ci'][1]:.3f}] | "
        row += f"{v['dist_median_m']:.0f} / {v['dist_p90_m']:.0f} | " if "dist_median_m" in v else "- | "
        row += f"{v['sla_bias_m']:+.0f} / {v['sla_abs_m']:.0f} |" if "sla_bias_m" in v else "- |"
        if (g, s) == ("All-Year", "temporal"):
            row += f" {v.get('iou_winter', float('nan')):.4f} | {v.get('iou_summer', float('nan')):.4f} |"
        L.append(row)
    if "margin" in sc:
        mg = sc["margin"]
        L += ["", f"U-Net - {mg['vs']}: {mg['diff'] * 100:+.1f} points, 95% CI [{mg['ci'][0] * 100:+.1f}, {mg['ci'][1] * 100:+.1f}], "
                  f"positive in {mg['p_pos'] * 100:.1f}% of resamples", ""]
json.dump(out, open(os.path.join(os.path.dirname(D), "RERUN_PERSAMPLE.json"), "w"), indent=1)
open(os.path.join(os.path.dirname(D), "RERUN_PERSAMPLE.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
