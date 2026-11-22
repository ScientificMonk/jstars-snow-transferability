"""Class balance (R1, Fig. 3) on the data as evaluated: valid pixels (not all six bands zero) of the central patch
areas, per scenario and subset, and per glacier (RGI 6.0 ID in the sample names; RGI 7.0 ID from Table I).
  R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/class_balance_r1.py
-> rerun/class_balance.json (per subset, keys "<group>|<scenario>|<split>") and rerun/class_balance_glacier.csv"""
import os, sys, re, json, csv
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

RGI = {  # RGI 6.0 -> (No., name, RGI 7.0, spatial subset), Table I
    "00434": (1, "Tunsbergdalsbreen", "08-01968", "train"), "01126": (2, "Nigardsbreen", "08-01989", "test"),
    "01286": (3, "Austdalsbreen", "08-02011", "train"), "01106": (4, "Austerdalsbreen", "08-02322", "val"),
    "00824": (5, "Holåbreen A", "08-02085", "train"), "00835": (6, "Holåbreen B", "08-03218", "test"),
    "01245": (7, "Holåbreen C", "08-03243", "val"), "00868": (8, "Juvfonne", "08-03172", "train"),
    "00449": (9, "Hellstugubreen", "08-03336", "test"), "00966": (10, "Vestre Memurubreen", "08-03316", "train"),
    "01013": (11, "Austre Memurubreen", "08-03318", "val"), "00952": (12, "Memurubreen Ø A", "08-03319", "train"),
    "01010": (13, "Memurubreen Ø B", "08-03320", "train")}
RGI["other"] = (14, "Baklibreen (not in Table I)", "", "")
# names without RGI ID in the sample names -> RGI 6.0 (unique names; suffixless Holaabreen and MEMURUBREEN_O by their
# valid-pixel footprint, identical to Holaabreen C and Memurubreen O B; see diag_glacier_names.py / glacier_names.txt)
NAMES = {"Austdalsbreen": "01286", "Austerdalsbreen": "01106", "Austre Memurubrean": "01013", "Austre_Memurubrean": "01013",
         "Hellstugubrean": "00449", "Juvfonne": "00868", "Nigardsbreen": "01126", "Tunsbergdalsbreen": "00434",
         "Vestre Memurubrean": "00966", "Vestre_Memurubrean": "00966", "Baklibreen": "other"}


def glacier_id(name):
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
    if g.startswith("Hol"):                      # _C and the suffixless name (same footprint as C)
        return "01245"
    if g.startswith("MEMURUBREEN"):
        return "00952" if g.endswith("_A") else "01010"
    raise KeyError(name)


HERE = os.path.dirname(os.path.abspath(__file__))
tot, rows = {}, {}
for (g, s), stem in C.SCENARIOS.items():
    if g == "Folds":
        continue
    for sp in ("train", "val", "test"):
        t = dict(tiles=0, valid=0, snow=0)
        for tl in C.load_tiles(stem, sp):
            v = tl["valid"]; nv = int(v.sum()); ns = int((tl["y"].astype(bool) & v).sum())
            t["tiles"] += 1; t["valid"] += nv; t["snow"] += ns
            r6 = glacier_id(tl["name"])
            if r6 is None or nv == 0:
                continue
            base = tl["name"].split("_tile_")[0]
            e = rows.setdefault((g, s, sp, r6), dict(valid=0, snow=0, samples=set()))
            e["valid"] += nv; e["snow"] += ns; e["samples"].add(base)
        t["ratio"] = t["snow"] / max(t["valid"], 1)
        tot[f"{g}|{s}|{sp}"] = t
        print(g, s, sp, t["tiles"], t["valid"], round(t["ratio"], 3), flush=True)
json.dump(tot, open(os.path.join(HERE, "class_balance.json"), "w"), indent=1)
with open(os.path.join(HERE, "class_balance_glacier.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["group", "scenario", "subset", "no", "glacier", "rgi60", "rgi70", "spatial_subset", "samples",
                "valid_px", "snow_px", "snow_frac", "valid_km2"])
    for (g, s, sp, r6), e in sorted(rows.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2], RGI[kv[0][3]][0])):
        no, name, r7, ssub = RGI[r6]
        w.writerow([g, s, sp, no, name, "RGI60-08." + r6 if r6 != "other" else "", "RGI2000-v7.0-G-" + r7 if r7 else "", ssub, len(e["samples"]), e["valid"],
                    e["snow"], round(e["snow"] / e["valid"], 4), round(e["valid"] * 1e-4, 3)])
print("glacier rows", len(rows), "unknown ids", sorted({k[3] for k in rows} - set(RGI)))
