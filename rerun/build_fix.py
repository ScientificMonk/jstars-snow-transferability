"""R1 radiometric fix: put every tile of the six datasets on one conversion, TOA reflectance = (DN - 1000)/10000.

Why (rerun/check_offset_2022.py, check_offset_annual.py): the published tiles mix three conversions,
  * correct (DN/1e4 of the original-baseline product; most end-of-summer dates),
  * offset not removed (2022-08-31, processing baseline >= 04.00: all bands +0.100),
  * per-band scaled values (the All-Year winter/spring scenes; factors differ between datasets, e.g. x0.36 in
    All-Year spatial/temporal and x0.45 in All-Year mixed on the same date), with or without the offset.
The errors are linear per band (orig = a * true + b), so the original pixels are kept and only their
radiometry is corrected: (a, b) is estimated per (dataset, date, S2 tile) against the CDSE L1C product of the
same acquisition (baseline N0500/N0510: true = (DN - 1000)/1e4; 20 m bands nearest-neighbour onto 10 m) and
  * |a - 1| < 0.05 and |b| < 0.01           -> unchanged (byte-identical; covers the ~1-2 % recalibration),
  * |a - 1| < 0.05 and |b - 0.1| < 0.01     -> orig - 0.1,
  * |a - 1| >= 0.2 in some band            -> (orig - b) / a;  anything in between: CHECK, left unchanged.
Keeping the original pixels keeps them aligned with the labels: the reprocessed N05xx products are shifted by
1-2 px (non-uniformly) against the original products on some dates (geometric refinement), so copying L1C
pixels would misalign them. (a, b) comes from quantile matching (5th-95th percentile, valid pixels) of the
original tile and the L1C window at the tile's position, which is insensitive to such sub-tile shifts; only
tiles with B08 correlation r >= 0.98 and >= 2000 glacier pixels enter the estimate (median over tiles).
Tile position: per-glacier image georeference (end-of-summer crops) refined by NCC (+-4 px per crop, +-2 px
per tile), otherwise masked NCC of B08 (guided by the same glacier's end-of-summer crops, else coarse-to-fine
over the scene; further tiles of a crop predicted on the 256 px grid and refined).
Keys, attributes, labels, tiling and the glacier mask are unchanged.
Output: newdata_09072024/data_Norway_R1fix/; report rerun/fix_build/build_fix_report.json.
Run: PYTHONPATH=.reproenv python3 rerun/build_fix.py        (FIX_ONLY="YYYYMMDD|T32VxP,..." for a subset)
"""
import os, re, glob, json, shutil, time, unicodedata
import numpy as np, h5py, rasterio
from scipy.signal import fftconvolve

SRC = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway"
DST = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway_R1fix"
IMG = "/mnt/ws_share/Prashant_mnt/snowline/data/preprocessed/maskedImage_glacieWise/image_data/norway"
SAFE = "/mnt/ws_share/Prashant_mnt/snowline/data/L1C_CDSE_R1/safe_parts"
HERE = os.path.dirname(os.path.abspath(__file__))
REP = os.path.join(HERE, "fix_build", "build_fix_report.json")
STEMS = ["Spatial_norway", "Temporal_norway", "Mixed_norway", "annual_spatial", "annual_temporal", "annual_mixed"]
BANDS = ["B02", "B03", "B04", "B08", "B11", "B12"]
S, M = 256, 128
Q = np.linspace(5, 95, 19)


def norm(s):
    s = s.encode("latin-1", "ignore").decode("utf-8", "ignore") if "Ã" in s else s
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", re.sub(r"_RGI.*", "", s).lower())


def ymd(head):
    d = head.split("_")[0]
    return d[:8] if (len(d) > 8 and d[8] == "T") else d[4:8] + d[2:4] + d[0:2]


def ncc(scene, tmpl, mask):
    t = np.where(mask, tmpl - tmpl[mask].mean(), 0).astype(np.float64)
    m = mask.astype(np.float64); n = m.sum()
    sc = np.nan_to_num(scene.astype(np.float64), nan=0.0)
    num = fftconvolve(sc, t[::-1, ::-1], mode="valid")
    s1 = fftconvolve(sc, m[::-1, ::-1], mode="valid")
    s2 = fftconvolve(sc * sc, m[::-1, ::-1], mode="valid")
    den = np.sqrt(np.maximum(s2 - s1 * s1 / n, 1e-12) * (t * t).sum())
    return num / den


def search(b8, tmpl, mask, r0, c0, rad):
    """best top-left (r, c, score) of tmpl in b8 within [r0-rad, r0+rad] x [c0-rad, c0+rad]."""
    h, w = tmpl.shape
    if mask.sum() < 30:
        return None
    ra, ca = max(r0 - rad, 0), max(c0 - rad, 0)
    sub = b8[ra:r0 + rad + h, ca:c0 + rad + w]
    if sub.shape[0] < h or sub.shape[1] < w:
        return None
    q = ncc(sub, tmpl, mask)
    if not np.isfinite(q).any():
        return None
    a = np.unravel_index(np.nanargmax(q), q.shape)
    return ra + int(a[0]), ca + int(a[1]), float(q[a])


def search_box(b8, tmpl, mask, r_a, c_a, r_b, c_b):
    rc, cc, rad = (r_a + r_b) // 2, (c_a + c_b) // 2, max(r_b - r_a, c_b - c_a) // 2 + 1
    return search(b8, tmpl, mask, rc, cc, rad)


def coarse_to_fine(b8, tmpl, mask, f=4):
    hs, ws = (b8.shape[0] // f) * f, (b8.shape[1] // f) * f
    sc = np.nanmean(b8[:hs, :ws].reshape(hs // f, f, ws // f, f), axis=(1, 3))
    th, tw = (tmpl.shape[0] // f) * f, (tmpl.shape[1] // f) * f
    mf = mask[:th, :tw].reshape(th // f, f, tw // f, f).mean(axis=(1, 3))
    tsum = np.where(mask, tmpl, 0)[:th, :tw].reshape(th // f, f, tw // f, f).sum(axis=(1, 3))
    tc = np.where(mf > 0, tsum / np.maximum(mf * f * f, 1), 0)
    mc = mf > 0.5
    if mc.sum() < 10:
        return None
    q = ncc(sc, tc, mc)
    if not np.isfinite(q).any():
        return None
    a = np.unravel_index(np.nanargmax(q), q.shape)
    return search(b8, tmpl, mask, int(a[0]) * f, int(a[1]) * f, 2 * f + 2)


def read_scene(date, tile):
    p = glob.glob(os.path.join(SAFE, f"S2*_MSIL1C_{date}T*_N05*_{tile}_*.SAFE"))
    assert p, (date, tile)
    out = []
    for b in BANDS:
        with rasterio.open(glob.glob(os.path.join(p[0], f"*_{b}.jp2"))[0]) as s:
            a = s.read(1).astype(np.float32)
            if b == "B02":                                 # 10 m reference grid (read first)
                tr, shape = s.transform, a.shape
        if a.shape[0] * 2 == shape[0]:                    # 20 m -> 10 m, nearest neighbour
            a = np.repeat(np.repeat(a, 2, 0), 2, 1)
        a[a == 0] = np.nan
        out.append((a - 1000.0) / 1e4)
    return np.stack(out, -1), tr, os.path.basename(p[0])


def window(X, r, c, h, w):
    new = np.full((h, w, X.shape[-1]), np.nan, np.float32)
    r1, c1 = max(r, 0), max(c, 0); r2, c2 = min(r + h, X.shape[0]), min(c + w, X.shape[1])
    if r2 > r1 and c2 > c1:
        new[r1 - r:r2 - r, c1 - c:c2 - c] = X[r1:r2, c1:c2]
    return new


def locate(f, tiles, base, tile, gl, b8, st, eos):
    """-> ({key: (r, c, score)}, how)"""
    first = max(tiles, key=lambda t: int((np.asarray(f[t[0]]["features"])[..., :6] != 0).any(-1).sum()))
    F = np.asarray(f[first[0]]["features"])[..., 3]; mk = F != 0; h_t = F.shape[0]
    pos = {}
    img = os.path.join(IMG, base + ".tif")
    if os.path.exists(img) and h_t == 512:
        with rasterio.open(img) as s:
            c0, r0 = ~st * (s.transform.c, s.transform.f)
        r0, c0 = int(round(r0)), int(round(c0))
        pr, pc = r0 + first[1] * S - M, c0 + first[2] * S - M
        res = search(b8, F, mk, pr, pc, 4)
        dr, dc = (res[0] - pr, res[1] - pc) if res else (0, 0)
        for k, i, j in tiles:
            pr, pc = r0 + i * S - M + dr, c0 + j * S - M + dc
            T = np.asarray(f[k]["features"])[..., 3]
            pos[k] = search(b8, T, T != 0, pr, pc, 2) or (pr, pc, None)
        return pos, f"image{'' if (dr, dc) == (0, 0) else f' shift {dr:+d},{dc:+d}'}"
    best, boxes = None, set()
    for (tl, g), lst in eos.items():
        if tl == tile and (g.startswith(norm(gl)[:6]) or norm(gl).startswith(g[:6])):
            for tr, (H, W) in lst:
                c, r = ~st * (tr.c, tr.f)
                boxes.add((int(r) - 300, int(c) - 300, int(r) + H + 300 - h_t, int(c) + W + 300 - h_t))
    for bx in sorted(boxes):
        res = search_box(b8, F, mk, *bx)
        if res and (best is None or res[2] > best[2]):
            best = res
        if best and best[2] > 0.995:
            break
    how = "eos-guided"
    if best is None or best[2] < 0.98:
        best = coarse_to_fine(b8, F, mk) or (0, 0, 0.0); how = "full-scene"
    pos[first[0]] = best
    i0, j0 = first[1], first[2]
    for k, i, j in tiles:
        if k == first[0]:
            continue
        pr, pc = best[0] + (i - i0) * S, best[1] + (j - j0) * S
        T = np.asarray(f[k]["features"])[..., 3]; mk2 = T != 0
        res = search(b8, T, mk2, pr, pc, 48)
        if res is None or res[2] < 0.98:
            res2 = search(b8, T, mk2, pr, pc, 400)
            res = res2 if res2 and (res is None or res2[2] > res[2]) else res
        pos[k] = res or (pr, pc, None)
    return pos, how


def decide(fits):
    """median (a, b) per band over tiles -> (kind, a[6], b[6])"""
    F = np.array(fits)                                    # tiles x 6 x 2
    a, b = np.median(F[:, :, 0], 0), np.median(F[:, :, 1], 0)
    # correctly converted dates differ from the reprocessed (Collection-1) products by the ~1-2 % recalibration
    # (a = 0.98-0.99, b < 0.002 on 2017-08-22); the conversion errors are far larger (a = 0.36-0.77 or 1.5, b = 0.1)
    if np.all(np.abs(a - 1) < 0.05) and np.all(np.abs(b) < 0.01):
        return "unchanged", a, b
    if np.all(np.abs(a - 1) < 0.05) and np.all(np.abs(b - 0.1) < 0.01):
        return "minus 0.1", a, b
    if np.any((np.abs(a - 1) >= 0.05) & (np.abs(a - 1) < 0.2)):
        return "CHECK (not changed)", a, b
    return "rescaled", a, b


def main():
    os.makedirs(DST, exist_ok=True); os.makedirs(os.path.dirname(REP), exist_ok=True)
    files = {}
    for st in STEMS:
        for sp in ("train", "val", "test"):
            fn = f"{st}_{sp}.hdf5"
            if not os.path.exists(os.path.join(DST, fn)):
                shutil.copyfile(os.path.join(SRC, fn), os.path.join(DST, fn) + ".part")
                os.replace(os.path.join(DST, fn) + ".part", os.path.join(DST, fn))
            files[fn] = h5py.File(os.path.join(DST, fn), "r+")
    scenes = {}
    for fn, f in files.items():
        for k in f:
            n = str(f[k].attrs.get("patch_name", k))
            base, i, j = re.match(r"(.*)_tile_(\d+)_(\d+)$", n).groups()
            head = base.split("_norway_", 1)[0]
            scenes.setdefault((ymd(head), head.split("_")[1]), {}).setdefault((fn, base), []).append((k, int(i), int(j)))
    eos = {}
    for p in glob.glob(os.path.join(IMG, "*.tif")):
        m = re.match(r"\d{8}_(T32V[LM]P)_norway_(.*)\.tif$", os.path.basename(p))
        if m:
            with rasterio.open(p) as s:
                eos.setdefault((m.group(1), norm(m.group(2))), []).append((s.transform, s.shape))
    rep = json.load(open(REP)) if os.path.exists(REP) else {}
    only = [s for s in os.environ.get("FIX_ONLY", "").split(",") if s]
    for (date, tile), crops in sorted(scenes.items()):
        sk = f"{date}|{tile}"
        if (only and sk not in only) or rep.get(sk, {}).get("done"):
            continue
        t0 = time.time()
        X, st, prod = read_scene(date, tile)
        b8 = X[..., 3]
        srep = dict(product=prod, crops={}, groups={}, low_r=[])
        fits = {}                                         # stem -> list of per-tile (a, b) x 6
        for (fn, base), tiles in sorted(crops.items()):
            f = files[fn]
            pos, how = locate(f, tiles, base, tile, base.split("_norway_", 1)[1], b8, st, eos)
            srep["crops"][f"{fn}|{base}"] = how
            stem = fn.rsplit("_", 1)[0]
            for k, i, j in tiles:
                old = np.asarray(f[k]["features"])[..., :6].astype(np.float64)
                valid = (old != 0).any(-1)
                if valid.sum() < 2000:
                    continue
                r, c, _ = pos[k]
                new = window(X, r, c, *old.shape[:2]).astype(np.float64)
                ok = valid & np.isfinite(new).all(-1)
                if ok.sum() < 2000:
                    continue
                rr = float(np.corrcoef(old[..., 3][ok], new[..., 3][ok])[0, 1])
                if rr < 0.98:
                    srep["low_r"].append(dict(file=fn, name=str(f[k].attrs.get("patch_name", k)), r=round(rr, 4)))
                    continue
                fits.setdefault(stem, []).append([np.polyfit(np.percentile(new[..., bi][ok], Q),
                                                             np.percentile(old[..., bi][ok], Q), 1) for bi in range(6)])
        for stem in sorted({fn.rsplit("_", 1)[0] for fn, _ in crops}):
            if stem not in fits:
                srep["groups"][stem] = dict(kind="NO ESTIMATE", tiles=0)
                continue
            kind, a, b = decide(fits[stem])
            srep["groups"][stem] = dict(kind=kind, tiles=len(fits[stem]), a=a.round(4).tolist(), b=b.round(4).tolist(),
                                        a_iqr=np.subtract(*np.percentile(np.array(fits[stem])[:, :, 0], [75, 25], 0)).round(4).tolist())
            if kind == "unchanged" or kind.startswith("CHECK"):
                continue
            for (fn, base), tiles in crops.items():
                if fn.rsplit("_", 1)[0] != stem:
                    continue
                f = files[fn]
                for k, _, _ in tiles:
                    x = np.asarray(f[k]["features"])
                    o = x[..., :6].astype(np.float64); valid = (o != 0).any(-1)
                    y = o - 0.1 if kind == "minus 0.1" else (o - b) / a
                    y = np.where(valid[..., None], np.maximum(y, 1e-4), 0)
                    x[..., :6] = y.astype(x.dtype)
                    f[k]["features"][...] = x
        srep["done"] = True; srep["seconds"] = round(time.time() - t0)
        rep[sk] = srep
        json.dump(rep, open(REP, "w"), indent=1)
        for f in files.values():
            f.flush()
        print(f"{date} {tile}: " + "; ".join(f"{s.replace('_norway', '').replace('annual_', 'AY-')} {g['kind']}"
              + (f" a={g['a'][3]:.3f} b={g['b'][3]:+.3f} (B08, {g['tiles']} t)" if 'a' in g else "")
              for s, g in srep["groups"].items()) + f" | low r {len(srep['low_r'])} | {srep['seconds']} s", flush=True)
    for f in files.values():
        f.close()


if __name__ == "__main__":
    main()
