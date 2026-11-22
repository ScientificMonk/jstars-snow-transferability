"""Fig. 6 (R1, bar version in the layout of the original submission): test-set IoU of the supervised methods with
optical input, optical + DEM and optical + DEM + slope, for the four scenarios of the topography experiment.
Values: rerun/RERUN_TOPO_fix.csv (corrected data; U-Net mean +- 1 sd of three training runs, error bars).
  python rerun/figures/fig6_topo_bars.py <out dir>"""
import os, sys, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "figures")
rows = list(csv.DictReader(open(os.path.join(HERE, "RERUN_TOPO_fix.csv"))))
V = {(r["method"], r["group"], r["scenario"]): r for r in rows}
METHODS = [("RandomForest", "RF", "#9b2a9b"), ("GradientBoosting", "GB", "#ff8c00"),
           ("SVM", "SVM", "#1e7b1e"), ("UNet_orig", "U-Net", "#1f3fff")]
SCEN = [("End-of-Summer", "spatial", "Spatial-\nSummer"), ("End-of-Summer", "temporal", "Temporal-\nSummer"),
        ("End-of-Summer", "mixed", "Mixed-\nSummer"), ("All-Year", "mixed", "Mixed-\nAllYear")]
INPUTS = [("_optical", "Optical"), ("+DEM", "Optical + DEM"), ("+DEMSLP", "Optical + DEM + slope")]
INK, MUTED, GRID = "#1f1f1e", "#52514e", "#e4e3df"
plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans", "axes.edgecolor": MUTED})

fig, ax = plt.subplots(figsize=(7.16, 3.5))
w, gap_s, gap_i = 0.17, 0.62, 1.0
x0, xt, xl, xg = 0.0, [], [], []
for ii, (ik, iname) in enumerate(INPUTS):
    xs = []
    for si, (g, s, sname) in enumerate(SCEN):
        c0 = x0 + si * (4 * w + gap_s)
        for mi, (m, mlab, col) in enumerate(METHODS):
            r = V[(m, g, s)]
            y = float(r["iou" + ik]); e = float(r["sd" + ik])
            xb = c0 + mi * w
            ax.bar(xb, y, w * 0.92, color=col, edgecolor="white", lw=0.4, zorder=2)
            if e > 0:
                ax.errorbar(xb, y, yerr=e, color=INK, lw=0.8, capsize=1.8, zorder=3)
        xt.append(c0 + 1.5 * w); xl.append(sname); xs.append(c0)
    xg.append(((xs[0] - w / 2 + xs[-1] + 3.5 * w) / 2, xs[0] - w / 2, xs[-1] + 3.5 * w, iname))
    x0 = xs[-1] + 4 * w + gap_i
ax.set_ylim(0.74, 0.96); ax.set_yticks(np.arange(0.74, 0.961, 0.02))
ax.set_ylabel("Test-set IoU")
ax.set_xticks(xt, xl, fontsize=7.8)
ax.tick_params(axis="x", length=0, pad=3)
ax.yaxis.grid(True, color=GRID, lw=0.7, zorder=0); ax.set_axisbelow(True)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
for xc, a, b, name in xg:                                   # input configuration below each group
    ax.annotate("", xy=(a, -0.17), xytext=(b, -0.17), xycoords=("data", "axes fraction"),
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.9))
    ax.text(xc, -0.195, name, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, fontweight="bold", color=INK)
gb = float(V[("GradientBoosting", "End-of-Summer", "temporal")]["iou+DEMSLP"])
ax.legend(handles=[Patch(color=c, label=l) for _, l, c in METHODS], loc="upper center", ncol=4, frameon=False,
          bbox_to_anchor=(0.5, 1.115), fontsize=9.5, handlelength=1.2, columnspacing=1.6)
ax.set_xlim(-0.35, x0 - gap_i + 0.2)
fig.subplots_adjust(left=0.085, right=0.995, top=0.89, bottom=0.215)   # run/sd note is in the caption
fig.savefig(os.path.join(OUT, "fig6_topo_bars.png"), dpi=300); fig.savefig(os.path.join(OUT, "fig6_topo_bars.pdf"))
print("GB Temporal-Summer +DEM+slope", round(gb, 3))
