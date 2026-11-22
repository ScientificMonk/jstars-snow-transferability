"""Fig. 7 (R1): Spatial-Summer U-Net snowlines for the Jostedalsbreen area on 31 August 2022 (corrected input).

Input: the full T32VLP Level-1C product of 2022-08-31 (baseline 05.10), converted to TOA reflectance with the offset
of its metadata, (DN + RADIO_ADD_OFFSET) / QUANTIFICATION_VALUE, B11/B12 nearest-neighbour to 10 m.
Prediction unit: each connected ice complex (RGI 7.0 glaciers >= 0.1 km2 that touch each other, e.g. all outlets
of the Jostedalsbreen ice cap) is one image, clipped to the union of its outlines (outside -> 0), cropped to its
bounding box, tiled at 256 px from the top-left corner and predicted with the three End-of-Summer spatial U-Net runs
(majority vote). Predicting whole complexes instead of single outlines gives the network context across ice divides,
so the snowline is not cut at the divides.
Terrain shadow: from ArcticDEM on the 10 m grid and the solar position at the acquisition time (computed, NOAA
algorithm): cast shadow (terrain towards the sun above the solar elevation, ray-marched 5 km) or self-shadow
(illumination angle >= 87 deg). Shadowed glacier pixels are shown hatched-violet and carry no snowline.
  host (geopandas): python3 rerun/fig7_region.py prep          -> figures/fig7_inputs.npz
  TF              : R1_DATA=fix python3 rerun/fig7_region.py predict  -> figures/fig7_masks.npz
  host            : PYTHONPATH=.reproenv python3 rerun/fig7_region.py draw   -> figures/fig7_jostedal.{png,pdf}"""
import os, sys, glob, json, re, math, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "figures")
DATE = os.environ.get("FIG7_DATE", "2022-08-31")                 # scene date; FIG7_DATE=2026-08-25 etc.
_D = DATE.replace("-", "")
SAFE = sorted(p for p in glob.glob("/mnt/ws_share/Prashant_mnt/snowline/data/L1C_CDSE_R1/safe_parts/"
                                   f"S2*_MSIL1C_{_D}T*_T32VLP_*.SAFE") if os.path.exists(os.path.join(p, "MTD_MSIL1C.xml")))[0]
TAG = "" if DATE == "2022-08-31" else "_" + _D                    # output file suffix
RGI7 = "/mnt/ws_share/Prashant_mnt/data_global/rgi_v7/RGI2000-v7.0-G-08_scandinavia/RGI2000_v7_0_G_08_scandinavia.shp"
DEM = "/mnt/ws_share/Prashant_mnt/snowline/data/preprocessed/dems/dem_norway.tif"
BOX = (376000, 6820000, 409800, 6858000)          # x0, y0, x1, y1 (UTM 32N)
BANDS = ["B02", "B03", "B04", "B08", "B11", "B12"]
T = 256
_T = re.search(r"_(\d{8}T\d{6})_", os.path.basename(SAFE)).group(1)
TIME = datetime.datetime.strptime(_T, "%Y%m%dT%H%M%S")              # UTC sensing time, from the product name
RAY = 500                                           # cast-shadow search, pixels (5 km)


def sun_position(t, lat, lon):
    """NOAA solar position -> (elevation deg, azimuth deg clockwise from north)."""
    jd = t.toordinal() + 1721424.5 + (t.hour + t.minute / 60 + t.second / 3600) / 24
    T_ = (jd - 2451545) / 36525
    L0 = (280.46646 + T_ * (36000.76983 + 0.0003032 * T_)) % 360
    M = 357.52911 + T_ * (35999.05029 - 0.0001537 * T_)
    e = 0.016708634 - T_ * (0.000042037 + 0.0000001267 * T_)
    C = (math.sin(math.radians(M)) * (1.914602 - T_ * (0.004817 + 0.000014 * T_)) +
         math.sin(math.radians(2 * M)) * (0.019993 - 0.000101 * T_) + math.sin(math.radians(3 * M)) * 0.000289)
    lam = L0 + C - 0.00569 - 0.00478 * math.sin(math.radians(125.04 - 1934.136 * T_))
    eps0 = 23 + (26 + (21.448 - T_ * (46.815 + T_ * (0.00059 - T_ * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * math.cos(math.radians(125.04 - 1934.136 * T_))
    dec = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lam))))
    y = math.tan(math.radians(eps / 2)) ** 2
    eqt = 4 * math.degrees(y * math.sin(2 * math.radians(L0)) - 2 * e * math.sin(math.radians(M)) +
                           4 * e * y * math.sin(math.radians(M)) * math.cos(2 * math.radians(L0)) -
                           0.5 * y * y * math.sin(4 * math.radians(L0)) - 1.25 * e * e * math.sin(2 * math.radians(M)))
    tst = (t.hour * 60 + t.minute + t.second / 60 + eqt + 4 * lon) % 1440
    ha = tst / 4 - 180
    zen = math.degrees(math.acos(math.sin(math.radians(lat)) * math.sin(math.radians(dec)) +
                                 math.cos(math.radians(lat)) * math.cos(math.radians(dec)) * math.cos(math.radians(ha))))
    a = math.degrees(math.acos((math.sin(math.radians(lat)) * math.cos(math.radians(zen)) - math.sin(math.radians(dec))) /
                               (math.cos(math.radians(lat)) * math.sin(math.radians(zen)))))
    az = (a + 180) % 360 if ha > 0 else (540 - a) % 360
    return 90 - zen, az


def shadow_mask(z, elev, az, pad):
    """z: DEM padded by `pad` px on every side (10 m). -> bool shadow on the unpadded grid."""
    H, W = z.shape[0] - 2 * pad, z.shape[1] - 2 * pad
    c = z[pad:pad + H, pad:pad + W]
    dx, dy = math.sin(math.radians(az)), -math.cos(math.radians(az))      # towards the sun: +col east, +row south
    tan_e = math.tan(math.radians(elev))
    cast = np.zeros((H, W), bool)
    for k in range(1, RAY + 1):
        r, s = int(round(k * dy)), int(round(k * dx))
        zs = z[pad + r:pad + r + H, pad + s:pad + s + W]
        cast |= (zs - c) > k * 10 * tan_e
    gy, gx = np.gradient(c, 10)                                            # rows increase southwards
    slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)      # downslope direction, clockwise from north
    zen = math.radians(90 - elev)
    cos_i = np.cos(zen) * np.cos(slope) + np.sin(zen) * np.sin(slope) * np.cos(math.radians(az) - aspect)
    return cast | (cos_i <= math.cos(math.radians(87)))


def prep():
    import rasterio, geopandas as gpd
    from rasterio.enums import Resampling
    from rasterio.features import rasterize
    from rasterio.windows import from_bounds
    from rasterio.warp import reproject
    from rasterio.transform import Affine
    from shapely.geometry import box
    from scipy.ndimage import label as cc_label
    mtd = open(os.path.join(SAFE, "MTD_MSIL1C.xml")).read()
    q = float(re.search(r"<QUANTIFICATION_VALUE[^>]*>(\d+)<", mtd).group(1))
    off = {int(b): float(v) for b, v in re.findall(r'RADIO_ADD_OFFSET band_id="(\d+)">(-?\d+)<', mtd)}
    bid = {"B02": 1, "B03": 2, "B04": 3, "B08": 7, "B11": 11, "B12": 12}
    with rasterio.open(glob.glob(os.path.join(SAFE, "*_B02.jp2"))[0]) as s:
        win = from_bounds(*BOX, transform=s.transform).round_offsets().round_lengths()
        tr = s.window_transform(win); H, W = int(win.height), int(win.width); crs = s.crs
    img = np.zeros((H, W, 6), np.float32)
    for c, b in enumerate(BANDS):
        with rasterio.open(glob.glob(os.path.join(SAFE, f"*_{b}.jp2"))[0]) as s:
            dn = s.read(1, window=from_bounds(*BOX, transform=s.transform), out_shape=(H, W),
                        resampling=Resampling.nearest).astype(np.float32)
        img[..., c] = np.where(dn > 0, (dn + off.get(bid[b], 0)) / q, 0)
    g = gpd.read_file(RGI7).to_crs(crs)
    g = g[g.intersects(box(*BOX)) & (g.area_km2 >= 0.1)].reset_index(drop=True)
    lab = rasterize([(geom, i + 1) for i, geom in enumerate(g.geometry)], out_shape=(H, W), transform=tr, dtype="int32")
    comp, n = cc_label(lab > 0, structure=np.ones((3, 3)))
    crops = {}
    for k in range(1, n + 1):
        m = comp == k
        if m.sum() < 200:
            continue
        rr, cc = np.where(m); r0, r1, c0, c1 = rr.min(), rr.max() + 1, cc.min(), cc.max() + 1
        x = img[r0:r1, c0:c1].copy(); x[~m[r0:r1, c0:c1]] = 0
        crops[f"c{k}"] = (r0, c0, x)
    # DEM on a padded grid, solar position at the window centre, shadow
    pad = RAY + 2
    trp = tr * Affine.translation(-pad, -pad)
    z = np.full((H + 2 * pad, W + 2 * pad), np.nan, np.float32)
    with rasterio.open(DEM) as s:
        reproject(rasterio.band(s, 1), z, src_nodata=s.nodata, dst_nodata=np.nan, dst_transform=trp, dst_crs=crs,
                  resampling=Resampling.bilinear)
    z[(z < -100) | (z > 3000)] = np.nan
    z = np.where(np.isfinite(z), z, 0.0).astype(np.float32)             # sea level where missing (fjords)
    lon, lat = gpd.GeoSeries([box(*BOX).centroid], crs=crs).to_crs(4326).iloc[0].coords[0]
    elev, az = sun_position(TIME, lat, lon)
    shade = shadow_mask(z, elev, az, pad)
    np.savez_compressed(os.path.join(OUT, f"fig7_inputs{TAG}.npz"), image=img, label=lab, complex=comp,
                        shadow=shade, dem=z[pad:pad + H, pad:pad + W], transform=np.array(tr)[:6],
                        sun=np.array([elev, az]), ids=np.array(list(crops)),
                        offsets=np.array([crops[k][:2] for k in crops]), **{f"crop_{k}": v[2] for k, v in crops.items()})
    g[["rgi_id", "glac_name", "area_km2", "cenlon", "cenlat"]].assign(
        cx=g.geometry.representative_point().x, cy=g.geometry.representative_point().y).to_csv(
        os.path.join(OUT, "fig7_glaciers.csv"), index=False)
    gl = lab > 0
    print(H, W, "glaciers", len(g), "complexes", len(crops), "largest",
          max(v[2].shape[:2] for v in crops.values()), f"sun elev {elev:.1f} az {az:.1f}",
          "shadow on glacier", round(float(shade[gl].mean()), 3))


def predict():
    import tensorflow as tf
    import common as C
    from run_unet import _pad, standardise
    for gpu in tf.config.list_physical_devices("GPU"):
        tf.config.experimental.set_memory_growth(gpu, True)
    z = np.load(os.path.join(OUT, f"fig7_inputs{TAG}.npz"))
    ids = list(z["ids"]); out = {}
    for f in sorted(glob.glob(os.path.join(C.RESULTS, "UNet_orig", "End-of-Summer_spatial_seed*.json"))):
        rec = json.load(open(f)); norm = rec["params"].get("norm", "tile")
        model = tf.keras.models.load_model(rec["model_file"], compile=False)
        for k in ids:
            x = z[f"crop_{k}"]; h0, w0 = x.shape[:2]; p = np.zeros((h0, w0), np.float32)
            for r in range(0, h0, T):
                for c in range(0, w0, T):
                    t_ = x[r:r + T, c:c + T]; h, w = t_.shape[:2]
                    if not t_.any():
                        continue
                    xi = standardise(t_) if norm == "tile" else t_.astype(np.float32)
                    q = model.predict_on_batch(_pad(xi)[None])[0, ..., 0]
                    a, b = (T - h) // 2, (T - w) // 2
                    p[r:r + h, c:c + w] = q[a:a + h, b:b + w]
            out.setdefault(k, []).append(p > 0.5)
        print("predicted", os.path.basename(f), flush=True)
        tf.keras.backend.clear_session()
    np.savez_compressed(os.path.join(OUT, f"fig7_masks{TAG}.npz"), **{k: np.mean(v, 0) > 0.5 for k, v in out.items()})


def draw():
    import csv
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from scipy.ndimage import binary_dilation, binary_erosion
    from per_sample_eval import snowline
    z = np.load(os.path.join(OUT, f"fig7_inputs{TAG}.npz")); m = np.load(os.path.join(OUT, f"fig7_masks{TAG}.npz"))
    img, lab, shade = z["image"], z["label"], z["shadow"]; H, W = lab.shape
    gl = lab > 0
    snow = np.zeros((H, W), bool); sl = np.zeros((H, W), bool)
    for k, (r0, c0) in zip(z["ids"], z["offsets"]):
        s = m[k]; h, w = s.shape; v = z[f"crop_{k}"].any(-1)
        snow[r0:r0 + h, c0:c0 + w] |= s & v
        sl[r0:r0 + h, c0:c0 + w] |= snowline(s & v, v)
    shade_g = shade & gl
    sl &= ~binary_dilation(shade_g, iterations=2)                        # no snowline drawn in or at terrain shadow
    edge = np.zeros_like(gl)                                             # outlines and divides between glaciers
    edge[:-1] |= lab[:-1] != lab[1:]; edge[1:] |= lab[1:] != lab[:-1]
    edge[:, :-1] |= lab[:, :-1] != lab[:, 1:]; edge[:, 1:] |= lab[:, 1:] != lab[:, :-1]
    SWIR = os.environ.get("FIG7_COMPOSITE") == "swir"                 # SWIR-NIR-green: snow cyan, ice dark blue, rock brown
    if SWIR:
        st = np.stack([img[..., 4], img[..., 3], img[..., 1]], -1)
        lo, hi = np.percentile(st[gl], 1, 0), np.percentile(st[gl], 99, 0)  # per-band stretch on glacier pixels
        rgb = np.clip((st - lo) / (hi - lo), 0, 1)
    else:
        rgb = np.clip(np.stack([img[..., 3], img[..., 2], img[..., 1]], -1) / 1.0, 0, 1) ** 1.1
    grey = 0.80 + 0.17 * np.clip(img[..., 3] / 0.5, 0, 1)                # surroundings: light neutral grey (NIR brightness)
    out = np.where(gl[..., None], rgb, np.repeat(grey[..., None], 3, -1))
    SH = np.array([0.42, 0.33, 0.62])                                    # terrain shadow: violet tint + hatching
    yy, xx = np.mgrid[0:H, 0:W]; hatch = ((xx + yy) % 14) < 3
    out[shade_g] = 0.45 * out[shade_g] + 0.55 * SH
    out[shade_g & hatch] = SH * 0.7
    OUTLINE = (0.86, 0.08, 0.08)                                       # glacier boundary red in all figures (as Figs. 1, 5)
    out[binary_dilation(sl, iterations=2) & gl] = (1.0, 0.80, 0.0)
    MARK = DATE == "2022-08-31"                                         # reference-glacier marking only for a reference date
    ROLE = {"RGI2000-v7.0-G-08-01968": "training", "RGI2000-v7.0-G-08-02322": "validation",
            "RGI2000-v7.0-G-08-01989": "test"}                         # reference glaciers in the window (spatial split)
    rows = list(csv.DictReader(open(os.path.join(OUT, "fig7_glaciers.csv"), encoding="utf-8")))
    for i, r in enumerate(rows):
        if r["rgi_id"] in ROLE and MARK:
            g_ = lab == i + 1
            ring = binary_dilation(g_, iterations=7) & ~binary_erosion(g_, iterations=4)   # thick outline (also inside, at ice divides)
            out[ring & ~gl | ring & g_] = OUTLINE                       # thick red outline (same colour as all boundaries)
    out[binary_dilation(edge & (gl | binary_dilation(gl)), iterations=1)] = OUTLINE
    fig, ax = plt.subplots(figsize=(7.16, 7.16 * H / W * 0.985))
    tr = z["transform"]; x0, y0 = tr[2], tr[5]
    ext = (x0, x0 + W * 10, y0 - H * 10, y0)
    ax.imshow(out, extent=ext, interpolation="nearest")
    m_edge = 1800
    for r in rows:
        if float(r["area_km2"]) < 4 or not r["glac_name"]:
            continue
        name = r["glac_name"]
        try:                                                             # Latin-1-decoded UTF-8 names in the shapefile
            name = name.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
        x = min(max(float(r["cx"]), ext[0] + m_edge + 200 * len(name) / 4), ext[1] - m_edge - 200 * len(name) / 4)
        y = min(max(float(r["cy"]), ext[2] + 700), ext[3] - 700)
        ref = r["rgi_id"] in ROLE and MARK
        sub_ = ("\n(spatial split: " + ROLE[r["rgi_id"]] + ")" if DATE == "2022-08-31" else "\n(reference glacier)")
        ax.text(x, y, name + (sub_ if ref else ""), fontsize=7 if ref else 6.5,
                fontweight="bold" if ref else "normal", ha="center", va="center", color="#1f1f1e",
                bbox=dict(boxstyle="round,pad=0.18", fc=(1, 1, 1, 0.9 if ref else 0.75), ec="#1f1f1e" if ref else "none", lw=0.6))
    xt = np.arange(np.ceil(ext[0] / 5000) * 5000, ext[1], 5000); yt = np.arange(np.ceil(ext[2] / 5000) * 5000, ext[3], 5000)
    ax.set_xticks(xt, [f"{v / 1000:.0f}" for v in xt], fontsize=8)
    ax.set_yticks(yt, [f"{v / 1000:.0f}" for v in yt], fontsize=8, rotation=90, va="center")
    ax.set_xlabel("Easting (km, UTM 32N)", fontsize=8.5, labelpad=2); ax.set_ylabel("Northing (km, UTM 32N)", fontsize=8.5, labelpad=2)
    ax.tick_params(length=2.5, pad=1.5)
    xs, ys = ext[1] - 7300, ext[2] + 2600                                # 5 km scale bar, lower right
    ax.plot([xs, xs + 5000], [ys, ys], color="#1f1f1e", lw=3, solid_capstyle="butt")
    ax.text(xs + 2500, ys + 450, "5 km", ha="center", va="bottom", fontsize=8.5,
            bbox=dict(boxstyle="round,pad=0.12", fc=(1, 1, 1, 0.8), ec="none"))
    ax.annotate("N", xy=(xs + 6300, ys + 2600), xytext=(xs + 6300, ys + 200), ha="center", va="center",
                fontsize=9.5, fontweight="bold", arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.6", lw=1.5, color="#1f1f1e"))
    ax.legend(handles=[Line2D([], [], color=(1.0, 0.80, 0.0), lw=2.5, label="predicted snowline (U-Net)"),
                       Line2D([], [], color=OUTLINE, lw=2.5, label="glacier outline and ice divide (RGI 7.0)")] +
                      ([Line2D([], [], color=OUTLINE, lw=5, label="labelled reference glacier (thick outline; subset in spatial split)")] if MARK else []) +
                      [
                       Patch(facecolor=0.45 * np.array([0.6, 0.65, 0.65]) + 0.55 * SH, edgecolor=SH * 0.7, hatch="////",
                             label="terrain shadow (not interpreted)")],
              loc="upper left", fontsize=8, framealpha=0.92)
    ax.text(0.01, 0.01, ("Unmarked glaciers are not part of the reference set." if MARK else "Scene outside the reference period (2017–2022)."), transform=ax.transAxes,
            ha="left", va="bottom", fontsize=8, style="italic", bbox=dict(boxstyle="round,pad=0.2", fc=(1, 1, 1, 0.85), ec="none"))
    ax.text(0.99, 0.045, "Sentinel-2, " + datetime.datetime.strptime(DATE, "%Y-%m-%d").strftime("%-d %b %Y") + " (" + ("SWIR1, NIR, green" if SWIR else "NIR, red, green") + ")", transform=ax.transAxes, ha="right", va="bottom",
            fontsize=8, bbox=dict(boxstyle="round,pad=0.2", fc=(1, 1, 1, 0.8), ec="none"))
    fig.subplots_adjust(0.05, 0.04, 0.995, 0.995)
    name = ("fig7_jostedal_swir" if SWIR else "fig7_jostedal") + TAG
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=300); fig.savefig(os.path.join(OUT, name + ".pdf"), dpi=300)
    lit = gl & ~shade
    print("glacier px", int(gl.sum()), "shadow frac", round(float(shade_g.sum() / gl.sum()), 3),
          "snow frac (all)", round(float(snow[gl].mean()), 3), "snow frac (lit)", round(float(snow[lit].mean()), 3),
          "sun", z["sun"])


if __name__ == "__main__":
    {"prep": prep, "predict": predict, "draw": draw}[sys.argv[1]]()
