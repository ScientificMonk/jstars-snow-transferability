"""Rebuild the topographic channels (ArcticDEM elevation, slope) for the End-of-Summer HDF5 tiles.

The original 7/8-band files (b7_norway_DEM_d*, b8_norway_DEMSLP_d*) are lost. The six-band tiles are
512x512 windows at stride 256 (128 px margin) cut from the georeferenced per-glacier images in
maskedImage_glacieWise/image_data/norway (checked with probe_tile_geo.py: centre 256x256 identical).
For every tile we therefore
  1. reproject ArcticDEM (dem_norway.tif, EPSG:3413, 10 m) and its slope (slope_norway.tif) onto the
     grid of that per-glacier image (bilinear),
  2. cut the same 512x512 window (rows i*256-128 ... i*256+384, cols likewise; outside image = 0),
  3. set DEM/slope to 0 where the six bands are all zero (no image data), as for the reflectances,
  4. verify that the six-band centre of the HDF5 tile equals the image window (max |diff| logged).
Output: one file per split with only the two new channels, same keys/attrs as the source file:
  data_Norway_topo/{stem}_topo_{split}.hdf5 : group[key]["topo"] float32 (512,512,2) = [DEM m, slope deg]
The six-band source files are not modified.  Run on y5:
  PYTHONPATH=.reproenv python3 rerun/build_topo.py            # all three End-of-Summer stems
"""
import os, re, sys, json, time, numpy as np, h5py, rasterio
from rasterio.warp import reproject, Resampling

DATA = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway"
OUT = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway_topo"
PRE = "/mnt/ws_share/Prashant_mnt/snowline/data/preprocessed"
IMG = f"{PRE}/maskedImage_glacieWise/image_data/norway"
DEM, SLOPE = f"{PRE}/dems/dem_norway.tif", f"{PRE}/slope/slope_norway.tif"
STEMS = sys.argv[1:] or ["Spatial_norway", "Temporal_norway", "Mixed_norway"]
T, M, S = 512, 128, 256          # tile size, margin, stride

_cache = {}


def topo_on_image_grid(base):
    """-> (image[H,W,6], topo[H,W,2]) on the grid of the per-glacier image `base`."""
    if base in _cache:
        return _cache[base]
    with rasterio.open(os.path.join(IMG, base + ".tif")) as src:
        im = src.read().transpose(1, 2, 0).astype(np.float32)
        tr, crs, (H, W) = src.transform, src.crs, src.shape
    topo = np.zeros((H, W, 2), np.float32)
    for c, p in enumerate((DEM, SLOPE)):
        with rasterio.open(p) as s:
            dst = np.full((H, W), np.nan, np.float32)
            reproject(rasterio.band(s, 1), dst, src_nodata=s.nodata, dst_nodata=np.nan, dst_transform=tr,
                      dst_crs=crs, resampling=Resampling.bilinear)
        bad = ~np.isfinite(dst) | (dst < -1000) | (dst > 1e6)
        dst[bad] = 0.0
        topo[..., c] = dst
    topo[np.all(im[..., :6] == 0, axis=-1)] = 0.0
    _cache.clear(); _cache[base] = (im, topo)
    return im, topo


def window(a, i, j):
    out = np.zeros((T, T) + a.shape[2:], a.dtype)
    r0, c0 = i * S - M, j * S - M
    rs, cs = max(r0, 0), max(c0, 0)
    re_, ce = min(r0 + T, a.shape[0]), min(c0 + T, a.shape[1])
    if re_ > rs and ce > cs:
        out[rs - r0:re_ - r0, cs - c0:ce - c0] = a[rs:re_, cs:ce]
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    report = {}
    for stem in STEMS:
        for sp in ("train", "val", "test"):
            src_p, dst_p = f"{DATA}/{stem}_{sp}.hdf5", f"{OUT}/{stem}_topo_{sp}.hdf5"
            t0, n, worst, missing, demless = time.time(), 0, 0.0, [], 0
            with h5py.File(src_p, "r") as f, h5py.File(dst_p + ".part", "w") as g:
                g.attrs["channels"] = "ArcticDEM elevation [m], slope [deg]"
                g.attrs["source"] = f"{DEM}; {SLOPE}; grid of {IMG}/<key prefix>.tif; window stride {S}, margin {M}"
                keys = sorted(f, key=lambda k: str(f[k].attrs.get("patch_name", k)))
                for k in keys:
                    a = f[k].attrs
                    name = str(a.get("patch_name", k))
                    base, i, j = re.match(r"(.*)_tile_(\d+)_(\d+)$", name).groups()
                    if not os.path.exists(os.path.join(IMG, base + ".tif")):
                        missing.append(name); continue
                    im, topo = topo_on_image_grid(base)
                    X = np.asarray(f[k]["features"])[..., :6]
                    ref = window(im[..., :6], int(i), int(j))
                    c = slice(M, M + S)
                    worst = max(worst, float(np.abs(X[c, c] - ref[c, c]).max()))
                    tw = window(topo, int(i), int(j))
                    tw[np.all(X == 0, axis=-1)] = 0.0
                    valid = ~np.all(X[c, c] == 0, axis=-1)
                    if valid.any() and not (tw[c, c, 0][valid] > 0).all():
                        demless += 1
                    d = g.create_group(k)
                    d.create_dataset("topo", data=tw, compression="gzip", compression_opts=4)
                    for an, av in a.items():
                        d.attrs[an] = av
                    n += 1
            os.replace(dst_p + ".part", dst_p)
            report[f"{stem}_{sp}"] = dict(tiles=n, missing_image=missing, max_abs_diff_centre=worst,
                                         tiles_with_valid_px_without_dem=demless, seconds=round(time.time() - t0))
            print(f"{stem}_{sp}: {n} tiles, missing {len(missing)}, max|diff| centre {worst:.3g}, "
                  f"tiles with DEM gaps {demless}, {time.time() - t0:.0f}s", flush=True)
            with open(f"{OUT}/build_topo_report.json", "w") as fh:
                json.dump(report, fh, indent=2)


if __name__ == "__main__":
    main()
