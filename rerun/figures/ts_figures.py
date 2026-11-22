"""Figs. 8-10 (R1): Nigardsbreen time series 2015-2026 with the End-of-Summer spatial U-Net (corrected data).
  Fig. 8  : one panel per year, false colour (SWIR1, NIR, green; one band stretch for all years) with the predicted
            snowline (3-seed majority mask)
  Fig. 9  : (a) SLA per year with interquartile range of snowline elevations and Theil-Sen trend,
            (b) SLA vs NVE annual balance Bn, (c) predicted snow-cover fraction per 100 m elevation bin
  Fig. 10 : predicted vs reference snow-cover fraction per 100 m bin on the six labelled Nigardsbreen dates
            (T32VLP samples of the spatial test set; Nigardsbreen is in the test set of the spatial split)
  R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/figures/ts_figures.py <out dir>"""
import os, sys, csv, json, glob
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import common as C
from per_sample_eval import snowline, elevation
TS = os.path.join(HERE, "timeseries")
OUT = sys.argv[1]
INK, MUTED, GRID = "#1f1f1e", "#52514e", "#e4e3df"
C1, C2 = "#eb6834", "#1baf7a"
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK})


def clean(ax):
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(color=GRID, linewidth=0.6); ax.set_axisbelow(True)


z = np.load(os.path.join(TS, "ts_inputs.npz")); m = np.load(os.path.join(TS, "ts_masks.npz"))
ims, valid, dem, dates = z["images"], z["valid"], z["dem"], list(z["dates"])
snow = np.mean([m[s].astype(np.float32) > 0.5 for s in sorted(m.files)], 0) > 0.5        # 3-seed majority
rows = list(csv.DictReader(open(os.path.join(TS, "ts_sla.csv"))))
st = json.load(open(os.path.join(TS, "ts_stats.json")))

# ---------------- Fig. 8: maps (zoomed on the snowline zone, SLA contour, patches < 1 ha not drawn)
from scipy.ndimage import binary_dilation
from ts_display import display_mask, map_window, MIN_PX
YEL, MAG, OUTL = (1.0, 0.80, 0.0), (0.86, 0.16, 0.86), (0.86, 0.08, 0.08)   # glacier boundary red, as in all figures
snow_d = [display_mask(snow[n], valid[n]) for n in range(len(dates))]
sl_d = [snowline(snow_d[n] & valid[n], valid[n]) for n in range(len(dates))]
r0, r1, c0, c1 = map_window(sl_d, valid[0].shape)
asp = (r1 - r0) / (c1 - c0)
pw = 7.16 / 4; fig = plt.figure(figsize=(7.16, 3 * pw * asp + 0.35))
SNG = np.stack([ims[..., 4], ims[..., 3], ims[..., 1]], -1)                 # SWIR1, NIR, green
LO, HI = np.percentile(SNG[valid], 1, 0), np.percentile(SNG[valid], 99, 0)   # common stretch: years comparable
H8 = 3 * pw * asp + 0.35
for n in range(len(dates)):
    col, row = n % 4, n // 4
    ax = fig.add_axes([col / 4 + 0.002, 1 - (row + 1) * pw * asp / H8 + 0.002, 1 / 4 - 0.004, pw * asp / H8 - 0.004])
    rgb = np.clip((SNG[n][r0:r1, c0:c1] - LO) / (HI - LO), 0, 1)
    v = valid[n][r0:r1, c0:c1]
    edge = v & ~np.pad(v, 1)[2:, 1:-1] | v & ~np.pad(v, 1)[:-2, 1:-1] | v & ~np.pad(v, 1)[1:-1, 2:] | v & ~np.pad(v, 1)[1:-1, :-2]
    img = rgb.copy(); img[~v] = 1.0
    img[binary_dilation(edge, iterations=3) & v] = OUTL
    img[binary_dilation(sl_d[n][r0:r1, c0:c1], iterations=1) & v] = YEL
    ax.imshow(img, interpolation="nearest")
    sla = float(rows[n]["sla_m"])
    zc = np.where(v, dem[r0:r1, c0:c1], np.nan)
    ax.contour(zc, levels=[sla], colors=[MAG], linewidths=1.0)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color(INK); sp.set_linewidth(0.6)
    ax.text(0.03, 0.97, f"{dates[n][:4]}", transform=ax.transAxes, ha="left", va="top", fontsize=10, fontweight="bold",
            color=INK, bbox=dict(boxstyle="round,pad=0.18", fc=(1, 1, 1, 0.8), ec="none"))
    ax.text(0.97, 0.97, f"{dates[n][5:7]}-{dates[n][8:]}\nSLA {sla:.0f} ± {float(rows[n]['sla_seed_sd_m']):.0f} m", transform=ax.transAxes, ha="right", va="top",
            fontsize=8, color=INK, bbox=dict(boxstyle="round,pad=0.18", fc=(1, 1, 1, 0.85), ec="none"))
    if n == len(dates) - 1:                                    # 1 km scale bar
        x0b, yb = (c1 - c0) * 0.60, (r1 - r0) * 0.93
        ax.plot([x0b, x0b + 100], [yb, yb], color=INK, lw=2.5, solid_capstyle="butt")
        ax.text(x0b + 50, yb - (r1 - r0) * 0.025, "1 km", ha="center", va="bottom", fontsize=8,
                bbox=dict(boxstyle="round,pad=0.1", fc=(1, 1, 1, 0.8), ec="none"))
fig.legend(handles=[Line2D([], [], color=YEL, lw=2.2, label="U-Net prediction: snowline"),
                    Line2D([], [], color=MAG, lw=1.6, label="SLA contour (label: mean ± sd of 3 runs)"),
                    Line2D([], [], color=OUTL, lw=2.2, label="glacier outline (RGI 7.0)")],
           loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.005), handlelength=2)
fig.savefig(os.path.join(OUT, "fig8_ts_maps.png"), dpi=300); fig.savefig(os.path.join(OUT, "fig8_ts_maps.pdf"), dpi=300)
plt.close(fig)

# ---------------- Fig. 9: SLA series, SLA vs Bn, SF by elevation
yr = np.array([int(r["year"]) for r in rows]); sla = np.array([float(r["sla_m"]) for r in rows])
q25 = np.array([float(r["sla_q25_m"]) for r in rows]); q75 = np.array([float(r["sla_q75_m"]) for r in rows])
fig = plt.figure(figsize=(7.16, 6.2))
gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.35], width_ratios=[1.15, 1], hspace=0.38, wspace=0.3)
a1, a2, a3 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])
BAR = "#cfcdc8"
a1.vlines(yr, q25, q75, color=BAR, lw=5, zorder=1)
a1.plot(yr, sla, "o", color=MAG, ms=5, mec="#fcfcfb", mew=0.8, zorder=3)
s, lo, hi = st["sla_theil_sen_per_yr"]
mid = np.median(sla) - s * np.median(yr)
a1.plot(yr, mid + s * yr, color=INK, lw=1.2, zorder=2)
a1.text(0.97, 0.03, f"trend {s:+.0f} m a$^{{-1}}$ (95% CI {lo:.0f}–{hi:.0f})\nMann–Kendall p = {st['sla_mann_kendall']['p']:.3f}",
        transform=a1.transAxes, ha="right", va="bottom", fontsize=8, color=INK)
a1.legend(handles=[Line2D([], [], marker="o", ls="none", color=MAG, mec="#fcfcfb", ms=5, label="SLA, mean of 3 U-Net runs"),
                   Line2D([], [], color=BAR, lw=5, label="IQR of snowline elevations"),
                   Line2D([], [], color=INK, lw=1.2, label="Theil–Sen trend")],
          loc="upper left", fontsize=7.5, frameon=False, handlelength=1.6, borderaxespad=0.2)
a1.set_ylim(1380, 1820)
a1.set_xticks(yr[::2]); a1.set_ylabel("Snowline altitude (m a.s.l.)"); a1.set_title("(a) SLA per year", fontsize=9.5, loc="left")
clean(a1)
k = [i for i, r in enumerate(rows) if r["bn_mwe"] not in ("", "None")]
bn = np.array([float(rows[i]["bn_mwe"]) for i in k])
a2.plot(bn, sla[k], "o", color=MAG, ms=5, mec="#fcfcfb", mew=0.8, zorder=3)
OFF = {2019: (-25, 3), 2021: (4, -8), 2016: (-25, -6), 2017: (4, 3)}   # avoid overlapping year labels
for i, b in zip(k, bn):
    a2.annotate(str(yr[i]), (b, sla[i]), xytext=OFF.get(int(yr[i]), (3, 2)), textcoords="offset points",
                fontsize=7.5, color=MUTED)
a2.set_xlim(-1.45, 1.6)
L = st["sla_on_bn"]; xb = np.array([bn.min(), bn.max()])
a2.plot(xb, L["intercept_m"] + L["slope_m_per_mwe"] * xb, color=INK, lw=1.0)
a2.legend(handles=[Line2D([], [], marker="o", ls="none", color=MAG, mec="#fcfcfb", ms=5, label="SLA of one year (2015–2025)"),
                   Line2D([], [], color=INK, lw=1.0, label="least-squares fit")],
          loc="upper right", fontsize=7.5, frameon=False, handlelength=1.6, borderaxespad=0.2)
a2.text(0.03, 0.03, f"Pearson r = {st['sla_vs_bn']['pearson_r']:.2f} (p = {st['sla_vs_bn']['p']:.2f})\n"
        f"Spearman ρ = {np.sign(st['sla_vs_bn']['spearman_rho']) * np.floor(abs(st['sla_vs_bn']['spearman_rho']) * 100 + 0.5) / 100:.2f}"
        f" (p = {st['sla_vs_bn']['p_s']:.3f})", transform=a2.transAxes,                 # round half up: -0.7455 -> -0.75
        ha="left", va="bottom", fontsize=8, color=INK)
a2.set_ylim(1440, 1780)
a2.set_xlabel("NVE annual balance $B_n$ (m w.e.)"); a2.set_ylabel("Snowline altitude (m a.s.l.)")
a2.set_title("(b) SLA vs. NVE mass balance", fontsize=9.5, loc="left")
clean(a2)
# (c) snow-cover fraction per 10 m elevation band, one colour per year (bands with < 50 pixels = 0.5 ha omitted)
YC = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf",
      "#bcbd22", "#000000", "#7f7f7f", "#1a237e"]                       # 12 distinct colours, one per year
MK = ["o", "s", "^", "D", "v", "P", "o", "s", "^", "D", "v", "P"]
BW = int(os.environ.get("TS_BIN", "50"))                    # elevation band width (m) for Fig. 9c and Fig. 10 (50 m: published)
SUF = "" if BW == 50 else f"_bin{BW}"
B10 = np.arange(1250, 1950 + BW, BW)


def band_fraction(z, s, bins, min_px=50):
    idx = np.digitize(z, bins) - 1
    return np.array([s[idx == b].mean() if (idx == b).sum() >= min_px else np.nan for b in range(len(bins) - 1)])


MODE9 = os.environ.get("TS_9C", "swap")      # swap (published R1): elevation on the y-axis; lines: elevation on x; heatmap
HEAT, SWAP = MODE9 == "heatmap", MODE9 == "swap"
SUF9 = {"heatmap": "_heatmap", "lines": "_lines"}.get(MODE9, "")
if HEAT:
    F = np.array([band_fraction(dem[valid[n] & np.isfinite(dem)], snow[n][valid[n] & np.isfinite(dem)], B10)
                  for n in range(len(dates))])
    cm = plt.get_cmap("Blues").copy(); cm.set_bad("#f2f2f0")
    im = a3.imshow(F, aspect="auto", cmap=cm, vmin=0, vmax=1, interpolation="nearest",
                   extent=(B10[0], B10[-1], len(dates) - 0.5, -0.5))
    xc = B10[:-1] + BW / 2
    for n in range(len(dates)):
        f = F[n]; k = np.where((f[:-1] < 0.5) & (f[1:] >= 0.5))[0]          # first upward crossing of 50 %
        if len(k):
            i = k[0]; x50 = xc[i] + (0.5 - f[i]) / (f[i + 1] - f[i]) * BW
            a3.plot([x50, x50], [n - 0.42, n + 0.42], color="#1f1f1e", lw=2.2, solid_capstyle="butt")
        a3.plot(float(rows[n]["sla_m"]), n, marker="D", ms=6, color=MAG, mec="white", mew=0.8, ls="none")
    a3.set_yticks(range(len(dates)), [d[:4] for d in dates], fontsize=8.5)
    a3.set_xlim(B10[0], B10[-1]); a3.set_xlabel("Elevation (m a.s.l.)")
    for sp in a3.spines.values():
        sp.set_visible(False)
    a3.tick_params(length=0)
    a3.set_title(f"(c) U-Net snow-cover fraction per {BW} m elevation band and year", fontsize=9.5, loc="left")
    cb = fig.colorbar(im, ax=a3, fraction=0.035, pad=0.015); cb.set_label("snow-cover fraction", fontsize=8.5)
    cb.ax.tick_params(labelsize=8)
    a3.legend(handles=[Line2D([], [], marker="D", ls="none", color=MAG, mec="white", ms=6, label="SLA (as in a)"),
                       Line2D([], [], color="#1f1f1e", lw=2.2, label="50 % snow cover reached")],
              loc="lower left", fontsize=8, frameon=True, framealpha=0.92, handlelength=1.5)
elif SWAP:
    for n, d in enumerate(dates):
        v = valid[n] & np.isfinite(dem)
        f = band_fraction(dem[v], snow[n][v], B10)
        a3.plot(f, B10[:-1] + BW / 2, "-", marker=MK[n], ms=3.5, color=YC[n], lw=1.0, label=d[:4])
    a3.axvline(0.5, color="#2ca02c", lw=1.0, ls="--", zorder=0)
    a3.set_ylim(1250, 1950); a3.set_xlim(-0.02, 1.02)
    a3.set_ylabel("Elevation (m a.s.l.)"); a3.set_xlabel("Snow-cover fraction")
    a3.set_title(f"(c) U-Net snow-cover fraction per {BW} m elevation band", fontsize=9.5, loc="left"); clean(a3)
    a3.legend(loc="upper left", ncol=2, fontsize=8, frameon=True, framealpha=0.9, handlelength=1.8, columnspacing=1.0)
else:
    for n, d in enumerate(dates):
        v = valid[n] & np.isfinite(dem)
        f = band_fraction(dem[v], snow[n][v], B10)
        a3.plot(B10[:-1] + BW / 2, f, "-", marker=MK[n], ms=2.6 if BW == 10 else 3.5, markevery=3 if BW == 10 else 1, color=YC[n], lw=1.0, label=d[:4])
    a3.axhline(0.5, color="#2ca02c", lw=1.0, ls="--", zorder=0)
    a3.set_xlim(1250, 1950); a3.set_ylim(-0.03, 1.03)
    a3.set_xlabel("Elevation (m a.s.l.)"); a3.set_ylabel("Snow-cover fraction")
    a3.set_title(f"(c) U-Net snow-cover fraction per {BW} m elevation band", fontsize=9.5, loc="left"); clean(a3)
    a3.legend(loc="lower right", ncol=2, fontsize=8, frameon=True, framealpha=0.9, handlelength=1.8, columnspacing=1.0)
fig.subplots_adjust(left=0.085, right=0.95 if HEAT else 0.985, top=0.95, bottom=0.075)
fig.savefig(os.path.join(OUT, f"fig9_ts_sla{SUF}{SUF9}.png"), dpi=300); fig.savefig(os.path.join(OUT, f"fig9_ts_sla{SUF}{SUF9}.pdf"))
plt.close(fig)

# ---------------- Fig. 10: predicted vs reference on the labelled dates (10 m bands, as Fig. 9c)
te = C.load_tiles("Spatial_norway", "test"); elev = elevation("Spatial_norway", te)
masks = [np.load(f) for f in sorted(glob.glob(os.path.join(C.RESULTS + "_persample", "UNet_orig_End-of-Summer_spatial_seed*_masks.npz")))]
P = [np.unpackbits(q["masks"], axis=-1)[..., :256].astype(bool) for q in masks]
S = {}
for i, tl in enumerate(te):
    base = tl["name"].split("_tile_")[0]
    if "Nigardsbreen" not in base or "T32VLP" not in base:
        continue
    h, w = tl["y"].shape; t, l = (256 - h) // 2, (256 - w) // 2
    runs = [p[i][t:t + h, l:l + w] for p in P]
    pr = np.mean(runs, 0) > 0.5
    v = tl["valid"]; e = S.setdefault(base[:8], dict(z=[], ref=[], pred=[], runs=[[] for _ in runs]))
    e["z"] += list(elev[tl["key"]][v]); e["ref"] += list(tl["y"][v].astype(bool)); e["pred"] += list(pr[v])
    for k_, r_ in enumerate(runs):
        e["runs"][k_] += list(r_[v])
keys = sorted(S, key=lambda d: d[4:] + d[2:4] + d[:2])
fig, axes = plt.subplots(2, 3, figsize=(7.16, 4.8), sharex=True, sharey=True, gridspec_kw=dict(wspace=0.08, hspace=0.28))
B100 = np.arange(1000, 2100, 100)
out = {}
for ax, d in zip(axes.flat, keys):
    zz, rf, pd_ = (np.array(S[d][k]) for k in ("z", "ref", "pred"))
    fr, fp = band_fraction(zz, rf, B10), band_fraction(zz, pd_, B10)
    fruns = np.array([band_fraction(zz, np.array(r_), B10) for r_ in S[d]["runs"]])
    ax.axhline(0.5, color="#2ca02c", lw=0.9, ls="--", zorder=0)
    ax.fill_between(B10[:-1] + BW / 2, np.nanmin(fruns, 0), np.nanmax(fruns, 0), color="#2a78d6", alpha=0.22, lw=0,
                    label="range of 3 U-Net runs", zorder=1)
    ax.plot(B10[:-1] + BW / 2, fr, "-s", color=C1, ms=2.2 if BW == 10 else 3.2, lw=1.0, label="manual reference")
    ax.plot(B10[:-1] + BW / 2, fp, "-o", color="#2a78d6", ms=2.2 if BW == 10 else 3.2, lw=1.0, label="U-Net prediction (majority of 3 runs)")
    f1, f2 = band_fraction(zz, rf, B100, 300), band_fraction(zz, pd_, B100, 300)   # 100 m bands: text statistics
    d10 = np.abs(fp - fr)
    out[d] = dict(max_abs_diff_pts_100m=round(float(np.nanmax(np.abs(f2 - f1)) * 100), 1),
                  max_abs_diff_pts_10m=round(float(np.nanmax(d10) * 100), 1),
                  mean_abs_diff_pts_10m=round(float(np.nanmean(d10) * 100), 1))
    ax.set_title(f"{d[4:]}-{d[2:4]}-{d[:2]}", fontsize=9.5); clean(ax)
    ax.set_xlim(1250, 1950); ax.set_ylim(-0.03, 1.03)
for ax in axes[1]:
    ax.set_xlabel("Elevation (m a.s.l.)")
for ax in axes[:, 0]:
    ax.set_ylabel("Snow-cover fraction")
h_, l_ = axes[0, 0].get_legend_handles_labels()
fig.legend([h_[l_.index(x)] for x in ("manual reference", "U-Net prediction (majority of 3 runs)", "range of 3 U-Net runs")],
           ["manual reference", "U-Net prediction (majority of 3 runs)", "range of 3 U-Net runs"],
           loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 0.0), handlelength=1.8)
fig.subplots_adjust(left=0.08, right=0.99, top=0.94, bottom=0.17)
fig.savefig(os.path.join(OUT, f"fig10_ts_ref{SUF}.png"), dpi=300); fig.savefig(os.path.join(OUT, f"fig10_ts_ref{SUF}.pdf"))
json.dump(out, open(os.path.join(OUT, f"fig10_ts_ref{SUF}.json"), "w"), indent=1)
print(out)
