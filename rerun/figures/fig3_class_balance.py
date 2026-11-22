"""Fig. 3 (R1): snow / non-snow valid pixels per subset, from rerun/class_balance.json
(the pixels the evaluation actually scores: centre 256x256 crops, valid = not all six bands zero;
recomputed with class_balance_r1.py on the corrected data, identical counts).
python rerun/figures/fig3_class_balance.py <out.png>     (published as S_A_Images/snow_distribution_R1.pdf)
"""
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "..", "class_balance.json")))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "fig3_class_balance.png")

SNOW, NONSNOW = "#2a78d6", "#eb6834"           # categorical slots 1-2 (validated, light surface): snow blue, non-snow orange
INK, MUTED, GRID = "#1f1f1e", "#5f5e5a", "#e4e3df"
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})

SPLITS = ["train", "val", "test"]
SCEN = [("spatial", "Spatial"), ("temporal", "Temporal"), ("mixed", "Mixed")]
fig, axes = plt.subplots(1, 2, figsize=(7.16, 2.9), sharey=True, gridspec_kw=dict(wspace=0.06))
w, gap = 0.78, 0.9
for ax, group in zip(axes, ["End-of-Summer", "All-Year"]):
    ticks, labels = [], []
    for gi, (key, name) in enumerate(SCEN):
        for si, sp in enumerate(SPLITS):
            r = d[f"{group}|{key}|{sp}"]
            x = gi * (len(SPLITS) + gap) + si
            ns, sn = (r["valid"] - r["snow"]) / 1e6, r["snow"] / 1e6
            ax.bar(x, ns, w, color=NONSNOW, edgecolor="white", linewidth=1.0)
            ax.bar(x, sn, w, bottom=ns, color=SNOW, edgecolor="white", linewidth=1.0)
            ax.text(x, ns + sn + 0.15, f"{r['ratio']:.2f}", ha="center", va="bottom", fontsize=7.5, color=INK)
            ticks.append(x); labels.append(sp)
        ax.text(gi * (len(SPLITS) + gap) + 1, -0.1, name, transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=9, fontweight="bold", color=INK)
    ax.set_xticks(ticks, labels, fontsize=8)
    ax.tick_params(axis="x", length=0, pad=2)
    ax.set_title(group, fontsize=10, fontweight="bold", color=INK, pad=6)
    ax.grid(axis="y", color=GRID, linewidth=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_xlim(-0.7, ticks[-1] + 0.7)
axes[0].set_ylabel("Valid pixels (millions)")
axes[0].set_ylim(0, 12.2)
fig.legend(handles=[Patch(color=SNOW, label="snow"), Patch(color=NONSNOW, label="non-snow")],
           loc="upper left", ncol=2, frameon=False, fontsize=8.5, bbox_to_anchor=(0.005, 1.01), handlelength=1.2)
fig.text(0.995, 0.985, "Numbers above bars: snow fraction", fontsize=7.5, color=MUTED, va="top", ha="right")
fig.subplots_adjust(left=0.075, right=0.995, top=0.84, bottom=0.16)
fig.savefig(out, dpi=300)
fig.savefig(os.path.splitext(out)[0] + ".pdf")
print("wrote", out)
