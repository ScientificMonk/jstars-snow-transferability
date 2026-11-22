"""Was the processing-baseline offset (DN - 1000) applied to the 2022-08-31 images used in the HDF5 files?
Compares the per-glacier preprocessed image (source of the HDF5 tiles) with the L1C product at the same
map coordinates: value = DN/10000 (no offset) or (DN-1000)/10000 (offset applied). A 2021 date is the control.
PYTHONPATH=.reproenv python3 rerun/check_offset_2022.py"""
import glob, os
import numpy as np
import rasterio
from rasterio.warp import transform as wtransform

IMG = "/mnt/ws_share/Prashant_mnt/snowline/data/preprocessed/maskedImage_glacieWise/image_data/norway"
SAFE = "/mnt/ws_share/Prashant_mnt/snowline/data/L1C_CDSE_R1/safe_parts"
BANDS = ["B02", "B03", "B04", "B08", "B11", "B12"]


def check(img, safe_glob):
    safes = glob.glob(os.path.join(SAFE, safe_glob))
    if not safes:
        print("no L1C product for", safe_glob); return
    with rasterio.open(img) as src:
        a = src.read().astype(np.float64)                     # bands x rows x cols
        valid = np.all(a[:6] != 0, axis=0)
        rr, cc = np.nonzero(valid)
        sel = np.random.default_rng(0).choice(len(rr), size=min(3000, len(rr)), replace=False)
        rr, cc = rr[sel], cc[sel]
        xs, ys = rasterio.transform.xy(src.transform, rr, cc)
        crs = src.crs
    print(f"\n{os.path.basename(img)}  ({src.count} bands, {len(rr)} sample px)  vs  {os.path.basename(safes[0])}")
    for bi, b in enumerate(BANDS):
        jp = glob.glob(os.path.join(safes[0], f"*_{b}.jp2"))
        if not jp:
            print(" ", b, "missing"); continue
        with rasterio.open(jp[0]) as j:
            X, Y = wtransform(crs, j.crs, xs, ys) if crs != j.crs else (xs, ys)
            dn = np.array([v[0] for v in j.sample(list(zip(X, Y)))], dtype=np.float64)
        v = a[bi, rr, cc]
        ok = dn > 0
        e_no = np.median(np.abs(v[ok] - dn[ok] / 1e4)); e_off = np.median(np.abs(v[ok] - (dn[ok] - 1000) / 1e4))
        print(f"  {b}: image median {np.median(v):.4f} | median |img - DN/1e4| = {e_no:.4f} | "
              f"median |img - (DN-1000)/1e4| = {e_off:.4f}  -> {'NO offset' if e_no < e_off else 'offset applied'}")


import sys
if len(sys.argv) > 1:                     # python check_offset_2022.py DDMMYYYY [glacier]
    d = sys.argv[1]; gl = sys.argv[2] if len(sys.argv) > 2 else "Nigardsbreen"
    for img in sorted(glob.glob(os.path.join(IMG, f"{d}_*{gl}*.tif"))):
        tile = "T32VLP" if "T32VLP" in img else "T32VMP"
        check(img, f"S2*_MSIL1C_{d[4:8]}{d[2:4]}{d[0:2]}*_{tile}_*.SAFE")
    sys.exit(0)
for img in sorted(glob.glob(os.path.join(IMG, "*31082022*Nigardsbreen*.tif")) + glob.glob(os.path.join(IMG, "*20220831*Nigardsbreen*.tif")))[:2]:
    tile = "T32VLP" if "T32VLP" in img else "T32VMP"
    check(img, f"S2A_MSIL1C_20220831*_{tile}_*.SAFE")
for img in sorted(glob.glob(os.path.join(IMG, "*05022019*.tif")) + glob.glob(os.path.join(IMG, "*20190205*.tif")))[:1]:
    tile = "T32VLP" if "T32VLP" in img else "T32VMP"
    check(img, f"S2A_MSIL1C_20190205*_{tile}_*.SAFE")
print("\nfiles found for 2022-08-31:", [os.path.basename(f) for f in glob.glob(os.path.join(IMG, "*2022*08*31*")) + glob.glob(os.path.join(IMG, "*31082022*"))][:6])
