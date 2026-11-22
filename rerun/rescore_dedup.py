"""R1 round 2: re-score the six test sets with one tile image per glacier-date (no retraining, no new predictions).

Nigardsbreen and Tunsbergdalsbreen lie in the overlap of Sentinel-2 tiles T32VLP and T32VMP. On the shared dates the
data contain both tile images: the T32VLP crop covers the whole outline (41.9 / 47.4 km2), the T32VMP crop is a
smaller copy of the same ground (identical labels, FP counts equal to within 0.1 %). Rule: for every glacier-date that
has a non-empty T32VLP image, the T32VMP image is dropped from scoring. In the mixed split the T32VMP copy of three test
images is in the training or validation subset; the variant 'leak-free' also drops those test images.

Input : per-sample confusion counts of every model (per_sample_eval.py) in <dir> (default results_fix_persample).
Output: RERUN_DEDUP.md / .json next to this script:
  pooled IoU / Precision / Recall / F1 per method and scenario (U-Net: mean and SD of three seeds) for
  'as reported' (all images; must reproduce RERUN_REPORT_fix), 'dedup' and, for the mixed split, 'leak-free';
  U-Net margin over the best other method with a paired group bootstrap (1000 resamples; groups = glaciers in the
  spatial splits, glacier-dates otherwise; groups without any counts dropped); snowline distance and SLA error medians;
  All-Year temporal winter / summer IoU.
python3 rerun/rescore_dedup.py [dir]"""
import os, sys, glob, json, csv
import numpy as np

H = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, "results_fix_persample")
METHODS = ["NIR", "SNOMAP", "KMeans", "SVM", "RandomForest", "GradientBoosting", "UNet"]
SCEN = [(g, s) for g in ("End-of-Summer", "All-Year") for s in ("spatial", "temporal", "mixed")]
B = 1000


def runs(m, g, s):
    pats = ["UNet_snownn", "UNet_orig"] if m == "UNet" else [m]
    for p in pats:
        if m == "UNet" and p == "UNet_snownn" and s == "mixed":
            continue
        fs = sorted(glob.glob(os.path.join(D, f"{p}_{g}_{s}_seed[0-9].json")))
        if fs:
            return [json.load(open(f, encoding="utf-8")) for f in fs]
    return []


def parts(name):                     # "26082020_T32VLP_norway_Nigardsbreen" -> (date key, tile, glacier)
    head, gl = name.split("_norway_", 1)
    d, t = head.split("_")[:2]
    return d, t, gl


def metrics(c):
    tp, fp, fn = c[..., 0], c[..., 1], c[..., 2]
    p, r = tp / np.maximum(tp + fp, 1), tp / np.maximum(tp + fn, 1)
    return dict(iou=tp / np.maximum(tp + fp + fn, 1), precision=p, recall=r, f1=2 * p * r / np.maximum(p + r, 1e-12))


# T32VMP copies in the mixed training / validation subsets (end-of-summer sample list; Mixed-AllYear shares them)
leak_src = set()
for x in csv.DictReader(open(os.path.join(H, "eos_sample_list.csv"), encoding="utf-8")):
    if x["scenario"] == "mixed" and x["split"] in ("train", "val") and int(x["valid_px"]) > 0:
        d, t, gl = parts(x["sample"])
        leak_src.add((d, gl))

rep = {(r["method"], r["group"], r["scenario"]): r for r in csv.DictReader(open(os.path.join(H, "RERUN_REPORT_fix.csv")))}
rng = np.random.default_rng(2026)
out, L = {}, ["# Re-scoring with one tile image per glacier-date (corrected data)", "",
              "Rule: on dates with a non-empty T32VLP image of a glacier, its T32VMP image (a smaller copy of the same ground) "
              "is not scored. Leak-free (mixed only): also without the test images whose T32VMP copy is in training/validation.", ""]
for g, s in SCEN:
    R = {m: r for m in METHODS if (r := runs(m, g, s))}
    names = [x["sample"] for x in next(iter(R.values()))[0]]
    vlp = {(parts(n)[0], parts(n)[2]) for n in names if parts(n)[1] == "T32VLP"
           and any(sum(x["c"]) for rr in R.values() for run in rr for x in run if x["sample"] == n)}
    drop_dup = {n for n in names if parts(n)[1] == "T32VMP" and (parts(n)[0], parts(n)[2]) in vlp}
    drop_leak = {n for n in names if s == "mixed" and parts(n)[1] == "T32VLP" and (parts(n)[0], parts(n)[2]) in leak_src}
    variants = {"reported": set(), "dedup": drop_dup}
    if s == "mixed":
        variants["leak-free"] = drop_dup | drop_leak
    res = {}
    for vname, drop in variants.items():
        keep = [n for n in names if n not in drop]
        key = (lambda n: parts(n)[2]) if s == "spatial" else (lambda n: (parts(n)[0], parts(n)[2]))
        cnt = {}
        for m, rr in R.items():
            per = []
            for run in rr:
                cs = {x["sample"]: np.array(x["c"], float) for x in run}
                per.append({n: cs[n] for n in keep})
            cnt[m] = per
        groups = sorted({key(n) for n in keep if any(cnt[m][si][n].sum() for m in cnt for si in range(len(cnt[m])))}, key=str)
        gi = {k: i for i, k in enumerate(groups)}
        arr = {}
        for m in cnt:
            a = np.zeros((len(cnt[m]), len(groups), 3))
            for si, per in enumerate(cnt[m]):
                for n, c in per.items():
                    if key(n) in gi:
                        a[si, gi[key(n)]] += c
            arr[m] = a
        sc = {}
        for m, a in arr.items():
            vals = [metrics(a[si].sum(0)) for si in range(len(a))]
            sc[m] = {k: float(np.mean([v[k] for v in vals])) for k in vals[0]}
            sc[m]["iou_sd"] = float(np.std([v["iou"] for v in vals], ddof=1)) if len(vals) > 1 else None
        idx = rng.integers(0, len(groups), size=(B, len(groups)))
        boot = {m: np.mean([metrics(a[si][idx].sum(1))["iou"] for si in range(len(a))], 0) for m, a in arr.items()}
        for m in arr:
            sc[m]["ci"] = [float(np.percentile(boot[m], 2.5)), float(np.percentile(boot[m], 97.5))]
        best = max((m for m in sc if m != "UNet"), key=lambda m: sc[m]["iou"])
        dd = boot["UNet"] - boot[best]
        margin = dict(vs=best, diff=sc["UNet"]["iou"] - sc[best]["iou"], ci=[float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))],
                      p_pos=float((dd > 0).mean()), distinct=len(groups))
        for m, rr in R.items():
            X = [x for run in rr for x in run if x["sample"] in keep and "dist_median_m" in x]
            Z = [x["sla_pred_m"] - x["sla_ref_m"] for run in rr for x in run if x["sample"] in keep and "sla_ref_m" in x]
            if X:
                sc[m]["dist_median_m"] = float(np.median([x["dist_median_m"] for x in X]))
                sc[m]["dist_p90_m"] = float(np.median([x["dist_p90_m"] for x in X]))
            if Z:
                sc[m]["sla_bias_m"] = float(np.median(Z)); sc[m]["sla_abs_m"] = float(np.median(np.abs(Z)))
            if (g, s) == ("All-Year", "temporal"):
                for nm, months in (("winter", (11, 12, 1, 2, 3, 4)), ("summer", (7, 8, 9))):
                    v = [metrics(np.sum([x["c"] for x in run if x["sample"] in keep and int(x["date"][4:6]) in months], 0))["iou"] for run in rr]
                    sc[m][f"iou_{nm}"] = float(np.mean(v))
        res[vname] = dict(dropped=sorted(drop), n_images=len(keep), groups=len(groups), methods=sc, margin=margin)
    # check against the report
    chk = max(abs(res["reported"]["methods"][m]["iou"] - float(rep[("UNet_orig" if m == "UNet" else m, g, s)]["iou_rerun"]))
              for m in res["reported"]["methods"] if (("UNet_orig" if m == "UNet" else m, g, s) in rep) and not (m == "UNet" and g == "All-Year" and s != "mixed"))
    out[f"{g}/{s}"] = res
    L += [f"## {g} / {s}", "", f"max |IoU reported-rescore - RERUN_REPORT_fix| = {chk:.1e}", ""]
    vn = list(res)
    L += ["| method | " + " | ".join(f"IoU {v}" for v in vn) + " | P / R / F1 dedup |", "|---|" + "---|" * (len(vn) + 1)]
    for m in METHODS:
        if m not in res["reported"]["methods"]:
            continue
        row = f"| {m} | " + " | ".join(f"{res[v]['methods'][m]['iou']:.4f}" for v in vn)
        md = res["dedup"]["methods"][m]
        row += f" | {md['precision']:.3f} / {md['recall']:.3f} / {md['f1']:.3f} |"
        L.append(row)
    for v in vn:
        mg = res[v]["margin"]
        L.append(f"- {v}: {res[v]['n_images']} images, {res[v]['groups']} groups; U-Net - {mg['vs']} = {mg['diff'] * 100:+.2f} points, "
                 f"95% CI [{mg['ci'][0] * 100:+.1f}, {mg['ci'][1] * 100:+.1f}], positive in {mg['p_pos'] * 100:.1f}%")
    for v in ("dedup",):
        md = res[v]["methods"]
        if "dist_median_m" in md["UNet"]:
            L.append(f"- dedup snowline: U-Net dist {md['UNet']['dist_median_m']:.0f}/{md['UNet']['dist_p90_m']:.0f} m vs {res[v]['margin']['vs']} "
                     f"{md[res[v]['margin']['vs']]['dist_median_m']:.0f}/{md[res[v]['margin']['vs']]['dist_p90_m']:.0f} m"
                     + (f"; SLA bias U-Net {md['UNet']['sla_bias_m']:+.0f} (abs {md['UNet']['sla_abs_m']:.0f}) m, "
                        f"pixel-wise {min(md[m]['sla_bias_m'] for m in md if m != 'UNet'):+.0f} to {max(md[m]['sla_bias_m'] for m in md if m != 'UNet'):+.0f} m"
                        if "sla_bias_m" in md["UNet"] else ""))
        if "iou_winter" in md["UNet"]:
            L.append("- dedup season split: " + ", ".join(f"{m} {md[m]['iou_winter']:.3f}/{md[m]['iou_summer']:.3f}" for m in METHODS if m in md))
    L.append("- dropped (dedup): " + ", ".join(res["dedup"]["dropped"]))
    if "leak-free" in res:
        L.append("- dropped additionally (leak-free): " + ", ".join(sorted(set(res["leak-free"]["dropped"]) - set(res["dedup"]["dropped"]))))
    L.append("")
json.dump(out, open(os.path.join(H, "RERUN_DEDUP.json"), "w"), indent=1)
open(os.path.join(H, "RERUN_DEDUP.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
