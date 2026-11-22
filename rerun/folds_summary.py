"""Composition of the leave-one-glacier-out / leave-one-year-out folds -> rerun/folds_composition.json."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
out = {}
for g, s in C.FOLD_KEYS:
    row = {}
    for sp in ("train", "val", "test"):
        T = C.load_tiles(C.SCENARIOS[(g, s)], sp)
        v = sum(int(t["valid"].sum()) for t in T); sn = sum(int(t["y"][t["valid"]].sum()) for t in T)
        m = [C.sample_meta(t["name"]) for t in T]
        row[sp] = dict(tiles=len(T), samples=len({x[0] for x in m}), glaciers=sorted({x[1] for x in m}),
                       years=sorted({x[2] for x in m}), valid_px=v, snow_frac=round(sn / max(v, 1), 3))
    out[s] = row
    print(f"{s:28s}", " | ".join(f"{sp}: {row[sp]['tiles']:4d} tiles {row[sp]['samples']:3d} smp snow {row[sp]['snow_frac']:.2f}" for sp in row), flush=True)
json.dump(out, open(os.path.join(C.HERE, "folds_composition.json"), "w"), indent=1)
