"""Subset assignment of every sample in the six data files (one row per glacier image = glacier, date, Sentinel-2 tile),
for the public repository: scenario, subset, sample name, date, tile, glacier (Table I No., RGI 6.0 / 7.0), number of
256x256 patches and of valid pixels (0 = no image data over the glacier; such entries enter no metric).
-> splits/<scenario>.csv and splits/all_scenarios.csv
R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/export_splits.py [outdir]"""
import os, sys, re, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from labels_by_date import glacier_id, NO, NAME

RGI7 = {1: "08-01968", 2: "08-01989", 3: "08-02011", 4: "08-02322", 5: "08-02085", 6: "08-03218", 7: "08-03243",
        8: "08-03172", 9: "08-03336", 10: "08-03316", 11: "08-03318", 12: "08-03319", 13: "08-03320", 14: "08-01964"}
RGI6 = {v: k for k, v in NO.items()}
RGI6[14] = "08.01114"
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "splits")
os.makedirs(OUT, exist_ok=True)
NAMES = {("End-of-Summer", "spatial"): "Spatial-Summer", ("End-of-Summer", "temporal"): "Temporal-Summer",
         ("End-of-Summer", "mixed"): "Mixed-Summer", ("All-Year", "spatial"): "Spatial-AllYear",
         ("All-Year", "temporal"): "Temporal-AllYear", ("All-Year", "mixed"): "Mixed-AllYear"}
HDR = ["scenario", "subset", "sample", "date", "tile", "glacier_no", "glacier", "rgi60", "rgi70", "patches", "valid_px"]
allrows = []
for (g, s), stem in C.SCENARIOS.items():
    if g == "Folds":
        continue
    rows = collections.OrderedDict()
    for sp in ("train", "val", "test"):
        for tl in C.load_tiles(stem, sp):
            base = tl["name"].split("_tile_")[0]
            d = base.split("_")[0]
            date = d[:8] if (len(d) > 8 and d[8] == "T") else d[4:8] + d[2:4] + d[0:2]
            tile = ([p for p in base.split("_") if p.startswith("T32V")] or [""])[0]
            no = NO[glacier_id(tl["name"])]
            k = (sp, base)
            if k not in rows:
                r6 = RGI6[no] if no == 14 else "08." + RGI6[no]
                rows[k] = [NAMES[(g, s)], sp, base, f"{date[:4]}-{date[4:6]}-{date[6:]}", tile, no, NAME[no], r6, RGI7[no], 0, 0]
            rows[k][9] += 1
            rows[k][10] += int(tl["valid"].sum())
    with open(os.path.join(OUT, NAMES[(g, s)] + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(HDR); w.writerows(rows.values())
    allrows += rows.values()
    print(NAMES[(g, s)], len(rows), "samples", flush=True)
with open(os.path.join(OUT, "all_scenarios.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(HDR); w.writerows(allrows)
