"""How many reference labels are in the data? Unique samples over all six data files (samples with image data only).
A label = one glacier on one date; the same glacier on the same date can appear twice as crops of the two
Sentinel-2 tiles (T32VLP, T32VMP), so counts are given with and without the tile.
R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/count_labels.py"""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from class_balance_r1 import glacier_id, RGI

EOS = ("07", "08", "09")                         # July-September = end-of-summer
with_tile, glacier_date = set(), set()
per_file = {}
for (g, s), stem in C.SCENARIOS.items():
    if g == "Folds":
        continue
    S = set()
    for sp in ("train", "val", "test"):
        for tl in C.load_tiles(stem, sp):
            if not tl["valid"].any():
                continue
            base = tl["name"].split("_tile_")[0]
            d = base.split("_")[0]
            date = d[:8] if (len(d) > 8 and d[8] == "T") else d[4:8] + d[2:4] + d[0:2]
            tile = [p for p in base.split("_") if p.startswith("T32V")]
            gid = glacier_id(tl["name"])
            S.add((date, gid, tile[0] if tile else ""))
    per_file[f"{g}|{s}"] = S
    with_tile |= S
for k, S in per_file.items():
    print(f"{k:24s} samples {len(S):4d}   glacier-dates {len({(d, g) for d, g, _ in S}):4d}")
glacier_date = {(d, g) for d, g, _ in with_tile}
eos = {x for x in glacier_date if x[0][4:6] in EOS}
print("ALL FILES: samples (incl. tile)", len(with_tile), "| glacier-dates", len(glacier_date),
      "| of which end-of-summer (Jul-Sep)", len(eos), "| other seasons", len(glacier_date) - len(eos))
print("dates", len({d for d, _ in glacier_date}), "| end-of-summer dates", len({d for d, _ in eos}))
print("glaciers", len({g for _, g in glacier_date}), sorted({RGI[g][1] for _, g in glacier_date}))
