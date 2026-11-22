"""Topographic channels (ArcticDEM elevation, slope) for All-Year mixed (annual_mixed_*), see build_topo.py.

annual_mixed_val/test are byte-identical to Mixed_norway_val/test, so their topo files are copies of
Mixed_norway_topo_{val,test} (key sets checked). For annual_mixed_train, every 512x512 tile is a window
(stride 256, margin 128) of a per-glacier crop. The crop is located on the Sentinel-2 10 m grid:
  * crop on disk (maskedImage_glacieWise/image_data/norway/<base>.tif): its geotransform (exact);
  * otherwise (winter/spring scenes): its offset in the full scene is found by masked normalised
    cross-correlation of band B08 between the tile centres and the CDSE L1C scene (safe_parts/*_B08.jp2).
    Search starts at the offset of the same glacier's end-of-summer crop (same outline, same S2 tile)
    with a +-64 px window; if no candidate gives r >= 0.9, the whole scene is searched. Every tile of the
    crop is then checked at the found offset (r per tile logged).
DEM / slope are reprojected (bilinear) onto each tile's 512x512 window grid and set to 0 where the six
bands are all zero.  Run on y5:  PYTHONPATH=.reproenv python3 rerun/build_topo_annual.py
"""
import os, re, csv, glob, json, time, shutil, unicodedata, numpy as np, h5py, rasterio
from rasterio.warp import reproject, Resampling
from affine import Affine
from scipy.signal import fftconvolve

DATA = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway"
OUT = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway_topo"
PRE = "/mnt/ws_share/Prashant_mnt/snowline/data/preprocessed"
IMG = f"{PRE}/maskedImage_glacieWise/image_data/norway"
DEM, SLOPE = f"{PRE}/dems/dem_norway.tif", f"{PRE}/slope/slope_norway.tif"
L1C = "/mnt/ws_share/Prashant_mnt/snowline/data/L1C_CDSE_R1"
T, M, S, R = 512, 128, 256, 64
B8 = 3


def norm(s):
    s = s.encode("latin-1", "ignore").decode("utf-8", "ignore") if "Ã" in s else s
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", s.lower())


def safe_for(date, tile):
    for mf in glob.glob(f"{L1C}/*manifest*.csv"):
        for r in csv.DictReader(open(mf)):
            if r["date"].replace("-", "") == date and r["tile"] == tile:
                d = os.path.join(L1C, "safe_parts", r["name"] if r["name"].endswith(".SAFE") else r["name"] + ".SAFE")
                b = glob.glob(f"{d}/*_B08.jp2")
                if b:
                    return b[0]
    return None


def ncc(scene, tmpl, mask):
    """masked NCC of tmpl (valid where mask) over scene -> map of r for every top-left offset."""
    t = np.where(mask, tmpl - tmpl[mask].mean(), 0).astype(np.float64)
    m = mask.astype(np.float64); n = m.sum()
    sc = scene.astype(np.float64)
    num = fftconvolve(sc, t[::-1, ::-1], mode="valid")
    s1 = fftconvolve(sc, m[::-1, ::-1], mode="valid")
    s2 = fftconvolve(sc * sc, m[::-1, ::-1], mode="valid")
    den = np.sqrt(np.maximum(s2 - s1 * s1 / n, 1e-9) * (t * t).sum())
    return num / den


def main():
    os.makedirs(OUT, exist_ok=True)
    rep = dict(copied={}, located={}, train={})
    # --- val / test: identical files -> copy topo after checking key sets
    for sp in ("val", "test"):
        with h5py.File(f"{DATA}/annual_mixed_{sp}.hdf5", "r") as a, h5py.File(f"{OUT}/Mixed_norway_topo_{sp}.hdf5", "r") as b:
            assert set(a) == set(b), sp
        shutil.copyfile(f"{OUT}/Mixed_norway_topo_{sp}.hdf5", f"{OUT}/annual_mixed_topo_{sp}.hdf5")
        rep["copied"][sp] = "copy of Mixed_norway_topo_" + sp
        print("copied", sp, flush=True)

    f = h5py.File(f"{DATA}/annual_mixed_train.hdf5", "r")
    groups = {}
    for k in f:
        base, i, j = re.match(r"(.*)_tile_(\d+)_(\d+)$", str(f[k].attrs["patch_name"])).groups()
        groups.setdefault(base, []).append((k, int(i), int(j)))
    eos = {}   # (normalised glacier, S2 tile) -> list of (transform, shape) of end-of-summer crops
    for p in glob.glob(f"{IMG}/*.tif"):
        m = re.match(r"\d{8}_(T32V[LM]P)_norway_(.*)\.tif$", os.path.basename(p))
        if m:
            with rasterio.open(p) as s:
                eos.setdefault((norm(m.group(2)), m.group(1)), []).append((s.transform, s.shape))

    win = {}   # key -> (window transform, crs, info)
    for base, tiles in sorted(groups.items()):
        p = os.path.join(IMG, base + ".tif")
        if os.path.exists(p):
            with rasterio.open(p) as s:
                for k, i, j in tiles:
                    win[k] = (s.transform * Affine.translation(j * S - M, i * S - M), s.crs, "image")
            continue
        date, tile, gl = re.match(r"(\d{8})T\d{6}_(T32V[LM]P)_norway_(.*)", base).groups()
        b8 = safe_for(date, tile)
        if b8 is None:
            raise SystemExit(f"no CDSE scene for {base}")
        with rasterio.open(b8) as s:
            sc = s.read(1).astype(np.float32); st, crs = s.transform, s.crs
        sc[sc == 0] = np.nan
        feats = {k: np.asarray(f[k]["features"])[M:M + S, M:M + S, :6] for k, _, _ in tiles}
        k0, i0, j0 = max(tiles, key=lambda t: (feats[t[0]].sum(-1) != 0).sum())
        tm = feats[k0][..., B8]; mk = feats[k0].sum(-1) != 0
        cands = []
        g = norm(gl)
        for (name, tl), lst in eos.items():
            if tl == tile and (name.startswith(g) or g.startswith(name)):
                for tr, _ in lst:
                    c, r = ~st * (tr.c, tr.f)
                    cands.append((int(round(r)) + i0 * S, int(round(c)) + j0 * S))
        best = (-1, None)
        filled = np.nan_to_num(sc, nan=np.nanmean(sc))
        for rc, cc in set(cands):
            r0, c0 = max(rc - R, 0), max(cc - R, 0)
            sub = filled[r0:rc + R + S, c0:cc + R + S]
            if sub.shape[0] < S or sub.shape[1] < S:
                continue
            q = ncc(sub, tm, mk); a = np.unravel_index(np.nanargmax(q), q.shape)
            if q[a] > best[0]:
                best = (float(q[a]), (r0 + a[0], c0 + a[1]))
        how = "eos-guided"
        if best[0] < 0.9:
            q = ncc(filled, tm, mk); a = np.unravel_index(np.nanargmax(q), q.shape)
            best, how = (float(q[a]), (int(a[0]), int(a[1]))), "full-scene"
        r_t, c_t = best[1]                      # top-left of tile (i0, j0) centre in the scene
        r_crop, c_crop = r_t - i0 * S, c_t - j0 * S
        rs = []
        for k, i, j in tiles:                   # check every tile at the found offset
            rr, cc = r_crop + i * S, c_crop + j * S
            x = feats[k]; mm = x.sum(-1) != 0
            sub = sc[max(rr, 0):rr + S, max(cc, 0):cc + S]
            if mm.sum() < 50 or sub.shape != (S, S):
                rs.append(None); continue
            ok = mm & np.isfinite(sub)
            rs.append(float(np.corrcoef(x[..., B8][ok], sub[ok])[0, 1]) if ok.sum() > 50 else None)
            win[k] = (st * Affine.translation(cc - M, rr - M), crs, "scene")
        for k, i, j in tiles:
            win.setdefault(k, (st * Affine.translation(c_crop + j * S - M, r_crop + i * S - M), crs, "scene"))
        good = [x for x in rs if x is not None]
        rep["located"][base] = dict(method=how, r_search=round(best[0], 4), scene=os.path.basename(b8),
                                    offset_rc=[int(r_crop), int(c_crop)], tiles=len(tiles),
                                    r_tiles_min=round(min(good), 4) if good else None,
                                    r_tiles_median=round(float(np.median(good)), 4) if good else None)
        print(base, rep["located"][base], flush=True)
        del sc, filled

    # --- reproject DEM / slope onto every tile window and write
    srcs = [rasterio.open(DEM), rasterio.open(SLOPE)]
    dst_p = f"{OUT}/annual_mixed_topo_train.hdf5"
    with h5py.File(dst_p + ".part", "w") as g:
        g.attrs["channels"] = "ArcticDEM elevation [m], slope [deg]"
        g.attrs["source"] = f"{DEM}; {SLOPE}; windows from per-glacier images or located in CDSE L1C scenes"
        gaps = 0
        for k in f:
            tr, crs, _ = win[k]
            topo = np.zeros((T, T, 2), np.float32)
            for c, s in enumerate(srcs):
                d = np.full((T, T), np.nan, np.float32)
                reproject(rasterio.band(s, 1), d, src_nodata=s.nodata, dst_nodata=np.nan, dst_transform=tr,
                          dst_crs=crs, resampling=Resampling.bilinear)
                d[~np.isfinite(d) | (d < -1000) | (d > 1e6)] = 0.0
                topo[..., c] = d
            X = np.asarray(f[k]["features"])[..., :6]
            topo[np.all(X == 0, axis=-1)] = 0.0
            v = ~np.all(X[M:M + S, M:M + S] == 0, axis=-1)
            gaps += int(v.any() and not (topo[M:M + S, M:M + S, 0][v] > 0).all())
            d = g.create_group(k); d.create_dataset("topo", data=topo, compression="gzip", compression_opts=4)
            for an, av in f[k].attrs.items():
                d.attrs[an] = av
    os.replace(dst_p + ".part", dst_p)
    rep["train"] = dict(tiles=len(win), from_image=sum(v[2] == "image" for v in win.values()),
                        from_scene=sum(v[2] == "scene" for v in win.values()), tiles_with_dem_gaps=gaps)
    print(rep["train"], flush=True)
    json.dump(rep, open(f"{OUT}/build_topo_annual_report.json", "w"), indent=2)


if __name__ == "__main__":
    main()
