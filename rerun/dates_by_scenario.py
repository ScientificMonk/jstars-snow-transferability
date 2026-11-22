"""Acquisition dates in the six data files (samples with image data only), with the subset per scenario
-> rerun/dates_by_scenario.csv and printed table.  R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/dates_by_scenario.py"""
import os, sys, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from per_sample_eval import sample_of

SC = [(g, s) for (g, s) in C.SCENARIOS if g != "Folds"]
role = collections.defaultdict(dict)          # date -> {scenario: set(subsets)}
nsamp = collections.defaultdict(lambda: collections.Counter())
tiles = collections.defaultdict(set)
for g, s in SC:
    for sp in ("train", "val", "test"):
        seen = set()
        for tl in C.load_tiles(C.SCENARIOS[(g, s)], sp):
            if not tl["valid"].any():
                continue
            base, date, gl = sample_of(tl["name"])
            if base in seen:
                continue
            seen.add(base)
            role[date].setdefault(f"{g}|{s}", set()).add(sp)
            nsamp[date][f"{g}|{s}"] += 1
            t = [p for p in base.split("_") if p.startswith("T32V")]
            if t:
                tiles[date].add(t[0])
cols = [f"{g}|{s}" for g, s in SC]
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dates_by_scenario.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "tiles"] + cols)
    for d in sorted(role):
        w.writerow([d, "+".join(sorted(tiles[d]))] + ["/".join(sorted(role[d].get(c, []))) + (f" ({nsamp[d][c]})" if c in role[d] else "") for c in cols])
print("date      ", " | ".join(c.replace("End-of-Summer", "EoS").replace("All-Year", "AY") for c in cols))
for d in sorted(role):
    print(d, " | ".join(("/".join(sorted(role[d].get(c, []))) or "-") for c in cols))
print(len(role), "dates")
