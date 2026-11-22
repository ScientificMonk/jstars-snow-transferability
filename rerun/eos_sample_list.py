"""List the end-of-summer samples (glacier-date-tile images) in the three End-of-Summer data files with their subset and
valid pixels, to compare with the July-2024 split sheet (DataPreperation_TrainValTestSepration.xlsx, DT1-DT3).
-> rerun/eos_sample_list.csv     R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/eos_sample_list.py"""
import os, sys, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

rows = collections.defaultdict(lambda: [0, 0])          # (scenario, split, base) -> [patches, valid px]
for s in ("spatial", "temporal", "mixed"):
    stem = C.SCENARIOS[("End-of-Summer", s)]
    for sp in ("train", "val", "test"):
        for tl in C.load_tiles(stem, sp):
            k = (s, sp, tl["name"].split("_tile_")[0])
            rows[k][0] += 1; rows[k][1] += int(tl["valid"].sum())
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eos_sample_list.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["scenario", "split", "sample", "patches", "valid_px"])
    for k in sorted(rows):
        w.writerow(list(k) + rows[k])
print(len(rows), "rows ->", out)
