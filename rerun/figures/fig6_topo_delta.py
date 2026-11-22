"""Fig. 6 (R1): change in test IoU (points) from adding ArcticDEM elevation (+DEM) and elevation + slope (+DEM+slope)
to the six Sentinel-2 bands, per method and scenario, corrected data (rerun/results_fix). U-Net: mean of three
seeds, error bar = 1 sd of the difference over seeds; classifiers: single runs.
python rerun/figures/fig6_topo_delta.py <results_fix dir> <out.png>"""
import os, sys, glob, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

RES = sys.argv[1]; out = sys.argv[2]
SCEN = [("End-of-Summer_spatial", "Spat.\nSum."), ("End-of-Summer_temporal", "Temp.\nSum."),
        ("End-of-Summer_mixed", "Mixed\nSum."), ("All-Year_mixed", "Mixed\nAY")]
METH = [("SVM", "SVM"), ("RandomForest", "Random Forest"), ("GradientBoosting", "Gradient Boosting"),
        ("UNet_orig", "U-Net")]
VAR = [("+DEM", "+ DEM", "#eb6834", "o"), ("+DEMSLP", "+ DEM + slope", "#1baf7a", "^")]
INK, MUTED, GRID = "#1f1f1e", "#52514e", "#e4e3df"
LIM = (-3.0, 3.5)
plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans", "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK})


def ious(m, s):
    return {json.load(open(f))["seed"]: json.load(open(f))["test"]["iou"] for f in glob.glob(os.path.join(RES, m, f"{s}_seed*.json"))}


fig, axes = plt.subplots(1, 4, figsize=(7.16, 3.4), sharey=True, gridspec_kw=dict(wspace=0.08))
table = []
for ax, (m, title) in zip(axes, METH):
    ax.axhline(0, color=MUTED, linewidth=0.9)
    ax.axhspan(-1, 1, color=GRID, alpha=0.45, linewidth=0, zorder=0)
    for xi, (s, lab) in enumerate(SCEN):
        base = ious(m, s)
        for vi, (suf, vlab, col, mk) in enumerate(VAR):
            var = ious(m + suf, s)
            seeds = sorted(set(base) & set(var))
            if not seeds:
                continue
            d = np.array([(var[k] - base[k]) * 100 for k in seeds])
            y, e = d.mean(), (d.std() if len(d) > 1 else 0)
            x = xi + (vi - 0.5) * 0.32
            table.append((m, s, suf, round(float(y), 2), len(d)))
            if y < LIM[0]:                                     # outlier: arrow at the axis edge, value as text
                ax.annotate(f"{y:.1f}", xy=(x, LIM[0] + 0.05), xytext=(x + 0.08, LIM[0] + 1.1), fontsize=8.5, color=INK,
                            ha="left", arrowprops=dict(arrowstyle="-|>", color=col, lw=1.2))
                continue
            if e:
                ax.errorbar(x, y, yerr=e, fmt="none", ecolor=col, elinewidth=1.2, capsize=0, zorder=2)
            ax.scatter(x, y, s=36, marker=mk, color=col, edgecolor="#fcfcfb", linewidth=1.0, zorder=3)
    ax.set_xticks(range(len(SCEN)), [l for _, l in SCEN], fontsize=8.5)
    ax.tick_params(axis="x", length=0, pad=3)
    ax.set_xlim(-0.6, len(SCEN) - 0.4); ax.set_ylim(*LIM)
    ax.set_title(title, fontsize=10, fontweight="bold", color=INK, pad=5)
    ax.tick_params(axis="y", labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.6); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
axes[0].set_ylabel("IoU change vs. optical only (points)", fontsize=10)
fig.legend(handles=[Line2D([], [], marker=mk, color=col, linestyle="none", markersize=6.5, label=vlab) for _, vlab, col, mk in VAR],
           loc="upper right", ncol=2, frameon=False, fontsize=9.5, bbox_to_anchor=(0.995, 1.01), handletextpad=0.3)
fig.text(0.085, 0.885, "U-Net: mean ± 1 sd of 3 training runs;  SVM, RF, GB: single deterministic run.  Grey band: ±1 point",
         fontsize=8, color=MUTED, va="center")
fig.subplots_adjust(left=0.085, right=0.995, top=0.76, bottom=0.16)
fig.savefig(out, dpi=300); fig.savefig(os.path.splitext(out)[0] + ".pdf")
json.dump(table, open(os.path.splitext(out)[0] + ".json", "w"), indent=0)
print("wrote", out); [print(r) for r in table]
