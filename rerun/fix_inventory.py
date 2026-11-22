"""Inventory for the radiometric fix: every (date, S2 tile) in the six datasets, number of crops/tiles, whether a
per-glacier image and an L1C product exist on disk. -> rerun/fix_build/inventory.json
PYTHONPATH=.reproenv python3 rerun/fix_inventory.py"""
import os, glob, json, re
import h5py

D = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway"
IMG = "/mnt/ws_share/Prashant_mnt/snowline/data/preprocessed/maskedImage_glacieWise/image_data/norway"
SAFE = "/mnt/ws_share/Prashant_mnt/snowline/data/L1C_CDSE_R1/safe_parts"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fix_build")
os.makedirs(OUT, exist_ok=True)


def ymd(head):
    d = head.split("_")[0]
    return d[:8] if (len(d) > 8 and d[8] == "T") else d[4:8] + d[2:4] + d[0:2]   # YYYYMMDDTHHMMSS or DDMMYYYY


imgs = {}
for f in glob.glob(os.path.join(IMG, "*.tif")):
    b = os.path.basename(f); m = re.match(r"(\d{8})_(T32V\w\w)_norway_(.+)\.tif", b)
    if m:
        d = m.group(1); imgs.setdefault((d[4:8] + d[2:4] + d[0:2], m.group(2)), []).append(m.group(3))
prods = {}
for p in glob.glob(os.path.join(SAFE, "*.SAFE")):
    m = re.match(r"S2\w_MSIL1C_(\d{8})T\d+_(N\d{4})_R\d+_(T32V\w\w)_", os.path.basename(p))
    if m:
        bands = sorted(re.search(r"_(B\d\w)\.jp2$", x).group(1) for x in glob.glob(os.path.join(p, "*.jp2")))
        prods[(m.group(1), m.group(3))] = dict(baseline=m.group(2), bands=bands, path=p)
inv = {}
for stem in ("Spatial_norway", "Temporal_norway", "Mixed_norway", "annual_spatial", "annual_temporal", "annual_mixed"):
    for sp in ("train", "val", "test"):
        with h5py.File(os.path.join(D, f"{stem}_{sp}.hdf5"), "r") as f:
            for k in f:
                n = str(f[k].attrs.get("patch_name", k))
                head, rest = n.split("_norway_", 1)
                d, tile = ymd(head), head.split("_")[1]
                crop = re.split(r"_tile_", rest)[0]
                e = inv.setdefault(f"{d}|{tile}", dict(date=d, tile=tile, tiles=0, crops=set(), stems=set()))
                e["tiles"] += 1; e["crops"].add(crop); e["stems"].add(stem)
rows = []
for key, e in sorted(inv.items()):
    p = prods.get((e["date"], e["tile"]))
    rows.append(dict(date=e["date"], tile=e["tile"], tiles=e["tiles"], crops=sorted(e["crops"]), stems=sorted(e["stems"]),
                     glacier_images=len(imgs.get((e["date"], e["tile"]), [])),
                     product=p["baseline"] if p else None,
                     product_complete=bool(p) and all(b in p["bands"] for b in ("B02", "B03", "B04", "B08", "B11", "B12"))))
json.dump(rows, open(os.path.join(OUT, "inventory.json"), "w"), indent=1)
print(f"{'date':8s} {'tile':6s} {'tiles':>5s} {'crops':>5s} {'img':>4s} {'L1C':6s} stems")
for r in rows:
    pr = (r["product"] or "-") + ("" if r["product_complete"] or not r["product"] else "!")
    print(f"{r['date']} {r['tile']} {r['tiles']:5d} {len(r['crops']):5d} {r['glacier_images']:4d} {pr:6s} "
          + ",".join(s.replace("_norway", "").replace("annual_", "AY-") for s in r["stems"]))
print("missing L1C:", sum(1 for r in rows if not r["product_complete"]), "of", len(rows))
