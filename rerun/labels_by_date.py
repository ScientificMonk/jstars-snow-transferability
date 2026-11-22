"""Every reference label in the six data files, listed per acquisition date: which glaciers (Table I No.) have a
label on that date, its valid and snow pixels, and the scenario/subset it is used in (samples with image data only).
-> rerun/labels_by_date.csv and printed table.   R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/labels_by_date.py"""
import os, sys, re, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

NO = {"00434": 1, "01126": 2, "01286": 3, "01106": 4, "00824": 5, "00835": 6, "01245": 7, "00868": 8,
      "00449": 9, "00966": 10, "01013": 11, "00952": 12, "01010": 13, "other": 14}
NAME = {1: "Tunsbergdalsbreen", 2: "Nigardsbreen", 3: "Austdalsbreen", 4: "Austerdalsbreen", 5: "Holåbreen No.5",
        6: "Holåbreen No.6", 7: "Holåbreen No.7", 8: "Juvfonne", 9: "Hellstugubrean", 10: "Vestre Memurubrean",
        11: "Austre Memurubrean", 12: "Memurubreen Ø No.12", 13: "Memurubreen Ø No.13", 14: "Baklibreen"}
NAMES = {"Austdalsbreen": "01286", "Austerdalsbreen": "01106", "Austre Memurubrean": "01013", "Austre_Memurubrean": "01013",
         "Hellstugubrean": "00449", "Juvfonne": "00868", "Nigardsbreen": "01126", "Tunsbergdalsbreen": "00434",
         "Vestre Memurubrean": "00966", "Vestre_Memurubrean": "00966", "Baklibreen": "other"}


def glacier_id(name):                              # same mapping as class_balance_r1.py
    m = re.search(r"RGI60-08_(\d{5})", name)
    if m:
        return m.group(1)
    g = name.split("_tile_")[0].split("norway_", 1)[1]
    if g in NAMES:
        return NAMES[g]
    if "breen_A" in g and g.startswith("Hol"):
        return "00824"
    if "breen_B" in g and g.startswith("Hol"):
        return "00835"
    if g.startswith("Hol"):
        return "01245"
    if g.startswith("MEMURUBREEN"):
        return "00952" if g.endswith("_A") else "01010"
    raise KeyError(name)


SHORT = {"End-of-Summer": "EoS", "All-Year": "AY"}
lab = {}                                           # (date, No.) -> dict(valid, snow, use=set, tiles=set)
for (g, s), stem in C.SCENARIOS.items():
    if g == "Folds":
        continue
    for sp in ("train", "val", "test"):
        seen = collections.defaultdict(lambda: [0, 0])     # per file: (date, No., tile) -> pixels, summed over patches
        for tl in C.load_tiles(stem, sp):
            v = tl["valid"]
            if not v.any():
                continue
            base = tl["name"].split("_tile_")[0]
            d = base.split("_")[0]
            date = d[:8] if (len(d) > 8 and d[8] == "T") else d[4:8] + d[2:4] + d[0:2]
            tile = ([p for p in base.split("_") if p.startswith("T32V")] or [""])[0]
            k = (date, NO[glacier_id(tl["name"])], tile)
            seen[k][0] += int(v.sum()); seen[k][1] += int((tl["y"].astype(bool) & v).sum())
        for (date, no, tile), (nv, ns) in seen.items():
            r = lab.setdefault((date, no), dict(px={}, use=set()))
            r["px"][tile] = max(r["px"].get(tile, (0, 0)), (nv, ns))    # same label in several files: keep one
            r["use"].add(f"{SHORT[g]}-{s}:{sp}")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "labels_by_date.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["date", "no", "glacier", "tiles", "valid_px", "snow_px", "snow_fraction", "used_in"])
    for (date, no) in sorted(lab):
        r = lab[(date, no)]
        nv = sum(p[0] for p in r["px"].values()); ns = sum(p[1] for p in r["px"].values())
        w.writerow([date, no, NAME[no], "+".join(sorted(r["px"])), nv, ns, f"{ns / nv:.3f}", " ".join(sorted(r["use"]))])
dates = sorted({d for d, _ in lab})
print(f"{len(lab)} glacier-date labels on {len(dates)} dates")
for d in dates:
    gl = sorted(no for dd, no in lab if dd == d)
    print(d, f"{len(gl):2d}", ", ".join(f"{n}({sum(p[1] for p in lab[(d, n)]['px'].values()) / sum(p[0] for p in lab[(d, n)]['px'].values()):.0%})" for n in gl))
