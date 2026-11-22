"""Time series (R1): end-of-summer acquisition of Nigardsbreen per year (2015-2026).

Rule (end-of-summer snowline = highest snowline before the first autumn snowfall):
  * candidates: 1 Aug - 30 Sep, the whole outline acquired (valid fraction >= 0.99 of the largest image of
    the glacier), L1C cloud mask <= 5 % where available (summer_2016_2025_cloud.csv; 2015 and 2026 have no
    mask check), and a spectral cloud test <= 2 % of the glacier (B11 > 0.2 and B02 > 0.3: bright in blue
    and SWIR, unlike snow), because the L1C mask misses thin cloud;
  * selected: the candidate with the lowest bright-snow fraction (NDSI > 0.6 and B08 > 0.55: snow, not firn
    or ice); the next two are kept as alternatives.
Images: snowline/data/L1C_CDSE_R1/summer_2016_2025 and ts_2015_2026 (per-glacier L1C, (DN - offset)/1e4).
Writes rerun/timeseries/ts_candidates.json and quicklooks.npz.   PYTHONPATH=.reproenv python3 rerun/ts_select_dates.py"""
import os, csv, json, glob, re
import numpy as np, rasterio

L1C = "/mnt/ws_share/Prashant_mnt/snowline/data/L1C_CDSE_R1"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "timeseries")
os.makedirs(OUT, exist_ok=True)
mask_cloud = {(r["date"], r["tile"]): r for r in csv.DictReader(open(os.path.join(L1C, "summer_2016_2025_cloud.csv")))
              if r["glacier"] == "Nigardsbreen"}
files = sorted(glob.glob(os.path.join(L1C, "summer_2016_2025", "*_Nigardsbreen_*_L1C.tif")) +
               glob.glob(os.path.join(L1C, "ts_2015_2026", "*_Nigardsbreen_*_L1C.tif")))
stats = []
for f in files:
    d, tile = re.search(r"_Nigardsbreen_(\d{4}-\d{2}-\d{2})_(T32V\w\w)_L1C", f).groups()
    if not ("2015" <= d[:4] <= "2026") or not ("08-01" <= d[5:] <= "09-30"):
        continue
    with rasterio.open(f) as s:
        a = s.read().astype(np.float32)
    v = np.all(np.isfinite(a), 0) & np.any(a != 0, 0)
    if not v.any():
        continue
    b2, b3, b8, b11 = a[0][v], a[1][v], a[3][v], a[4][v]
    ndsi = (b3 - b11) / np.maximum(b3 + b11, 1e-6)
    m = mask_cloud.get((d, tile))
    stats.append(dict(date=d, tile=tile, file=os.path.relpath(f, L1C), valid_px=int(v.sum()),
                      cloud_mask=float(m["cloud"]) if m and m["cloud"] else None,
                      cloud_spectral=round(float(np.mean((b11 > 0.2) & (b2 > 0.3))), 4),
                      snow_fraction=round(float(np.mean((ndsi > 0.6) & (b8 > 0.55))), 4)))
full = max(s["valid_px"] for s in stats)
cand = {}
for s in stats:
    if s["valid_px"] < 0.99 * full or s["cloud_spectral"] > 0.02 or (s["cloud_mask"] is not None and s["cloud_mask"] > 0.05):
        continue
    y = s["date"][:4]
    cur = cand.setdefault(y, {}).get(s["date"])
    if cur is None or s["tile"] == "T32VLP":
        cand[y][s["date"]] = s
pick, ql = {}, {}
for y in sorted(cand):
    L = sorted(cand[y].values(), key=lambda c: c["snow_fraction"])
    pick[y] = L[:3]
    for c in L[:2]:
        with rasterio.open(os.path.join(L1C, c["file"])) as src:
            a = src.read()[:, ::4, ::4]
        ql[f"{c['date']}_{c['tile']}"] = np.stack([a[4], a[3], a[2]], -1).astype(np.float16)
json.dump(pick, open(os.path.join(OUT, "ts_candidates.json"), "w"), indent=1)
np.savez_compressed(os.path.join(OUT, "quicklooks.npz"), **ql)
for y, L in pick.items():
    print(y, " | ".join(f"{c['date']} {c['tile']} snow {c['snow_fraction']:.2f} cloud {c['cloud_mask']}/{c['cloud_spectral']:.3f}" for c in L))
print("years without a candidate:", [str(y) for y in range(2015, 2027) if str(y) not in pick] or "none")
