"""GIS export of the R1 map figures (Fig. 7 Jostedalsbreen 2026-08-25, Fig. A1 2025-08-25, Fig. 8 Nigardsbreen 2015-2026) so that they
can be reproduced and restyled in QGIS. Reads the intermediate files of fig7_region.py and ts_unet.py.

Output folder (default rerun/gis_R1):
  maps_R1.gpkg  vectors (EPSG:32632)
      fig7_glaciers   RGI 7.0 outlines in the map window (rgi_id, name, area_km2, complex)
      fig7_snow       predicted snow (U-Net majority of 3 runs), polygons
      fig7_snowline   snowline = boundary of the snow polygons inside the glacier, glacier margin and shadow removed
      fig7_shadow     terrain shadow at acquisition (ArcticDEM, sun elev/az in the layer), glacier part
      fig7_extent     map window
      figA1_*         the same layers for 2025-08-25 (appendix figure)
      fig8_outline    Nigardsbreen RGI 7.0 outline
      fig8_snow       predicted snow per year (year, date)
      fig8_snowline   snowline per year as drawn in Fig. 8 (patches < 1 ha removed) with SLA, IQR, run sd, snow fraction, NVE Bn
      fig8_snowline_full  the same from the full prediction (used for the SLA)
      fig8_sla_contour    ArcticDEM contour at each year's SLA, inside the outline
      fig8_extent     zoom window of Fig. 8 (also tables/fig8_window.json)
      fig3_glaciers   the 13 reference glaciers (Table I): spatial-split subset, samples and snow share per scenario (Fig. 3)
                rasters (8-bit display composites, as in the figures)
      fig7_swir_nir_green, fig7_nir_red_green, fig8_swir_nir_green_<year>, fig8_nir_red_green_<year>
  rasters/       full-precision GeoTIFFs: TOA reflectance (6 bands B02,B03,B04,B08,B11,B12), snow masks (1 snow,
                 0 non-snow, 255 outside), shadow, DEM
  tables/        ts_sla.csv, ts_stats.json, fig10_ts_ref.json, fig6_topo_delta_fix.json, RERUN_TOPO_fix.csv
  host: python3 rerun/gis_export.py [out dir]     (system python3 on y1: geopandas, rasterio, shapely)"""
import os, sys, csv, json, shutil
import numpy as np
import rasterio, geopandas as gpd
from rasterio.features import shapes
from rasterio.transform import Affine
from shapely.geometry import shape, box, MultiLineString, LineString
from shapely.ops import unary_union, linemerge

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures"); TS = os.path.join(HERE, "timeseries")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "gis_R1")
RGI7 = "/mnt/ws_share/Prashant_mnt/data_global/rgi_v7/RGI2000-v7.0-G-08_scandinavia/RGI2000_v7_0_G_08_scandinavia.shp"
CRS = "EPSG:32632"
GPKG = os.path.join(OUT, "maps_R1.gpkg")
for d in ("rasters", "tables"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
if os.path.exists(GPKG):
    os.remove(GPKG)


def fixname(s):
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeError, AttributeError):
        return s


def polys(mask, tr):
    """bool mask -> list of shapely polygons (pixel-exact)."""
    return [shape(g) for g, v in shapes(mask.astype(np.uint8), mask=mask, transform=tr, connectivity=4) if v == 1]


def snowline_geom(snow, valid, tr, exclude=None):
    """boundary of the snow area inside `valid`, with the margin of `valid` (and `exclude` area) removed."""
    s = unary_union(polys(snow & valid, tr))
    if s.is_empty:
        return None
    margin = unary_union(polys(valid, tr)).boundary.buffer(0.5)
    line = s.boundary.difference(margin)
    if exclude is not None and exclude.any():
        line = line.difference(unary_union(polys(exclude, tr)).buffer(10))
    if line.is_empty:
        return None
    parts = [line] if isinstance(line, LineString) else list(getattr(line, "geoms", []))
    parts = [p for p in parts if isinstance(p, LineString)]
    m = linemerge(MultiLineString(parts)) if parts else None
    return m


def write_vec(gdf, layer):
    gdf.set_crs(CRS, allow_override=True).to_file(GPKG, layer=layer, driver="GPKG")
    print("vector", layer, len(gdf), flush=True)


def write_rgb(arr, tr, table):
    a = (np.clip(arr, 0, 1) * 254 + 1).astype(np.uint8)        # 0 reserved for nodata
    a[np.all(arr == 0, -1)] = 0
    with rasterio.open(GPKG, "w", driver="GPKG", width=a.shape[1], height=a.shape[0], count=3, dtype="uint8",
                       crs=CRS, transform=tr, nodata=0, RASTER_TABLE=table, APPEND_SUBDATASET="YES",
                       TILE_FORMAT="PNG") as d:
        d.write(a.transpose(2, 0, 1))
    print("raster", table, a.shape, flush=True)


def write_tif(name, arr, tr, dtype, nodata=None, desc=None):
    arr = arr if arr.ndim == 3 else arr[None]
    with rasterio.open(os.path.join(OUT, "rasters", name), "w", driver="GTiff", width=arr.shape[2], height=arr.shape[1],
                       count=arr.shape[0], dtype=dtype, crs=CRS, transform=tr, nodata=nodata, compress="deflate",
                       tiled=True, predictor=2 if dtype != "float32" else 3) as d:
        d.write(arr.astype(dtype))
        for i, s in enumerate(desc or []):
            d.set_band_description(i + 1, s)
    print("tif", name, flush=True)


BANDS = ["B02", "B03", "B04", "B08", "B11", "B12"]

# ------------------------------------------------------------------ Fig. 7 (2026-08-25) and Fig. A1 (2025-08-25)
for DATE7, PRE in (("2026-08-25", "fig7"), ("2025-08-25", "figA1")):
    DTAG = DATE7.replace("-", "")
    z = np.load(os.path.join(FIG, f"fig7_inputs_{DTAG}.npz")); m = np.load(os.path.join(FIG, f"fig7_masks_{DTAG}.npz"))
    img, lab, comp, shade, dem = z["image"], z["label"], z["complex"], z["shadow"], z["dem"]
    tr = Affine(*z["transform"]); H, W = lab.shape; elev, az = z["sun"]
    gl = lab > 0
    snow = np.zeros((H, W), bool); valid = np.zeros((H, W), bool)
    for k, (r0, c0) in zip(z["ids"], z["offsets"]):
        s = m[k]; h, w = s.shape; v = z[f"crop_{k}"].any(-1)
        snow[r0:r0 + h, c0:c0 + w] |= s & v; valid[r0:r0 + h, c0:c0 + w] |= v
    shade_g = shade & gl
    g = gpd.read_file(RGI7).to_crs(CRS)
    g = g[g.intersects(box(*rasterio.transform.array_bounds(H, W, tr)[::-1][::-1])) & (g.area_km2 >= 0.1)]
    x0, y1 = tr.c, tr.f; x1, y0 = x0 + W * tr.a, y1 + H * tr.e
    g = g[g.intersects(box(x0, y0, x1, y1)) & (g.area_km2 >= 0.1)].reset_index(drop=True)
    cx = g.geometry.representative_point()
    cid = [int(comp[min(max(int((y1 - p.y) / 10), 0), H - 1), min(max(int((p.x - x0) / 10), 0), W - 1)]) for p in cx]
    write_vec(gpd.GeoDataFrame(dict(rgi_id=g.rgi_id, name=[fixname(n) for n in g.glac_name], area_km2=g.area_km2.round(3),
                                    complex=cid), geometry=g.geometry), f"{PRE}_glaciers")
    write_vec(gpd.GeoDataFrame(dict(date=[DATE7]), geometry=[unary_union(polys(snow & valid, tr))]).explode(index_parts=False)
              .reset_index(drop=True), f"{PRE}_snow")
    sl = snowline_geom(snow, valid, tr, exclude=shade_g)
    write_vec(gpd.GeoDataFrame(dict(date=[DATE7], model=["UNet_orig End-of-Summer spatial, 3-run majority"]),
                               geometry=[sl]).explode(index_parts=False).reset_index(drop=True), f"{PRE}_snowline")
    write_vec(gpd.GeoDataFrame(dict(sun_elev_deg=[round(float(elev), 2)], sun_az_deg=[round(float(az), 2)]),
                               geometry=[unary_union(polys(shade_g, tr))]).explode(index_parts=False).reset_index(drop=True),
              f"{PRE}_shadow")
    write_vec(gpd.GeoDataFrame(dict(name=[f"{PRE} window"]), geometry=[box(x0, y0, x1, y1)]), f"{PRE}_extent")
    st = np.stack([img[..., 4], img[..., 3], img[..., 1]], -1)
    lo, hi = np.percentile(st[gl], 1, 0), np.percentile(st[gl], 99, 0)
    write_rgb(np.where(gl[..., None], np.clip((st - lo) / (hi - lo), 0, 1), 0), tr, f"{PRE}_swir_nir_green")
    write_rgb(np.clip(np.stack([img[..., 3], img[..., 2], img[..., 1]], -1), 0, 1) ** 1.1, tr, f"{PRE}_nir_red_green")
    write_tif(f"{PRE}_toa_reflectance_{DTAG}.tif", img.transpose(2, 0, 1), tr, "float32", 0, BANDS)
    write_tif(f"{PRE}_snow_mask.tif", np.where(valid, snow, 255), tr, "uint8", 255, ["snow"])
    write_tif(f"{PRE}_shadow.tif", np.where(gl, shade, 255), tr, "uint8", 255, ["terrain shadow"])
    write_tif(f"{PRE}_dem_arcticdem.tif", dem, tr, "float32", None, ["elevation m"])

# ------------------------------------------------------------------ Fig. 8
z = np.load(os.path.join(TS, "ts_inputs.npz")); mm = np.load(os.path.join(TS, "ts_masks.npz"))
ims, val, dates, dem8 = z["images"], z["valid"], list(z["dates"]), z["dem"]
tr8 = Affine(*z["transform"])
snow8 = np.mean([mm[s].astype(np.float32) > 0.5 for s in sorted(mm.files)], 0) > 0.5
rows = {r["date"]: r for r in csv.DictReader(open(os.path.join(TS, "ts_sla.csv")))}
o = gpd.read_file(RGI7).to_crs(CRS); o = o[o.rgi_id == "RGI2000-v7.0-G-08-01989"]
write_vec(gpd.GeoDataFrame(dict(rgi_id=o.rgi_id, name=[fixname(n) for n in o.glac_name]), geometry=o.geometry), "fig8_outline")
SNG8 = np.stack([ims[..., 4], ims[..., 3], ims[..., 1]], -1)        # SWIR1, NIR, green, one stretch for all years (Fig. 8)
LO8, HI8 = np.percentile(SNG8[val], 1, 0), np.percentile(SNG8[val], 99, 0)
sys.path.insert(0, HERE)
from ts_display import display_mask, map_window, MIN_PX
from per_sample_eval import snowline as _sl_px
import contourpy
S, L, LF, K = [], [], [], []
disp = [display_mask(snow8[n], val[n]) for n in range(len(dates))]
r0w, r1w, c0w, c1w = map_window([_sl_px(disp[n] & val[n], val[n]) for n in range(len(dates))], val[0].shape)
win = (tr8.c + c0w * 10, tr8.f - r1w * 10, tr8.c + c1w * 10, tr8.f - r0w * 10)
json.dump(dict(xmin=win[0], ymin=win[1], xmax=win[2], ymax=win[3], note="Fig. 8 zoom window, UTM 32N"),
          open(os.path.join(OUT, "tables", "fig8_window.json"), "w"), indent=1)
write_vec(gpd.GeoDataFrame(dict(name=["Fig. 8 window"]), geometry=[box(*win)]), "fig8_extent")
glac = unary_union(polys(val[0], tr8))
for n, d in enumerate(dates):
    r = rows[d]; att = dict(year=int(d[:4]), date=d)
    for p in polys(snow8[n] & val[n], tr8):
        S.append(dict(att, geometry=p))
    sa = dict(att, sla_m=float(r["sla_m"]), sla_q25_m=float(r["sla_q25_m"]), sla_q75_m=float(r["sla_q75_m"]),
              sla_run_sd_m=float(r["sla_seed_sd_m"]), snow_frac=float(r["snow_frac"]),
              bn_mwe=float(r["bn_mwe"]) if r["bn_mwe"] not in ("", "None") else None)
    L.append(dict(sa, min_patch_px=MIN_PX, geometry=snowline_geom(disp[n], val[n], tr8)))     # as drawn in Fig. 8
    LF.append(dict(sa, geometry=snowline_geom(snow8[n], val[n], tr8)))                       # full prediction
    zc = np.where(val[n], dem8, np.nan).astype(float)
    for seg in contourpy.contour_generator(z=zc).lines(float(r["sla_m"])):                # SLA contour, pixel centres
        if len(seg) > 1:
            xy = [(tr8.c + (c + 0.5) * 10, tr8.f - (rw + 0.5) * 10) for c, rw in seg]
            K.append(dict(att, sla_m=float(r["sla_m"]), geometry=LineString(xy).intersection(glac)))
    write_rgb(np.where(val[n][..., None], np.clip((SNG8[n] - LO8) / (HI8 - LO8), 0, 1), 0), tr8, f"fig8_swir_nir_green_{d[:4]}")
    write_rgb(np.where(val[n][..., None], np.clip(np.stack([ims[n][..., 3], ims[n][..., 2], ims[n][..., 1]], -1) / 1.05,
                                                   0, 1) ** 1.6, 0), tr8, f"fig8_nir_red_green_{d[:4]}")
write_vec(gpd.GeoDataFrame(S, crs=CRS), "fig8_snow")
write_vec(gpd.GeoDataFrame(L, crs=CRS), "fig8_snowline")
write_vec(gpd.GeoDataFrame(LF, crs=CRS), "fig8_snowline_full")
write_vec(gpd.GeoDataFrame(K, crs=CRS).explode(index_parts=False).reset_index(drop=True), "fig8_sla_contour")
for n, d in enumerate(dates):
    write_tif(f"fig8_toa_reflectance_{d.replace('-', '')}.tif", ims[n].transpose(2, 0, 1), tr8, "float32", 0, BANDS)
write_tif("fig8_snow_masks_2015_2026.tif", np.where(val, snow8, 255), tr8, "uint8", 255, dates)
write_tif("fig8_dem_arcticdem.tif", dem8, tr8, "float32", None, ["elevation m"])

# ------------------------------------------------------------------ Fig. 3 / Table I: the 13 reference glaciers
cb = list(csv.DictReader(open(os.path.join(HERE, "class_balance_glacier.csv"), encoding="utf-8")))
info = {}
for r in cb:
    if not r["rgi70"]:                       # Baklibreen (one Mixed-AllYear training sample, not in Table I): table only
        continue
    e = info.setdefault(r["rgi70"], dict(no=int(r["no"]), name=r["glacier"], rgi60=r["rgi60"], rgi70=r["rgi70"],
                                          spatial_subset=r["spatial_subset"]))
    k = ("eos" if r["group"] == "End-of-Summer" else "ay") + "_" + r["scenario"]
    e[k + "_samples"] = e.get(k + "_samples", 0) + int(r["samples"])
    e[k + "_valid"] = e.get(k + "_valid", 0) + int(r["valid_px"]); e[k + "_snow"] = e.get(k + "_snow", 0) + int(r["snow_px"])
rg = gpd.read_file(RGI7).to_crs(CRS); rg = rg[rg.rgi_id.isin(info)].set_index("rgi_id")
G3 = []
for k, e in sorted(info.items(), key=lambda kv: kv[1]["no"]):
    a = {x: e[x] for x in ("no", "name", "rgi60", "rgi70", "spatial_subset")}
    a["name"] = fixname(rg.loc[k, "glac_name"])                     # RGI 7.0 glac_name, as in Table I
    a["area_km2"] = round(float(rg.loc[k, "area_km2"]), 2)
    for sc in ("eos_spatial", "eos_temporal", "eos_mixed", "ay_spatial", "ay_temporal", "ay_mixed"):
        a[sc + "_samples"] = e.get(sc + "_samples", 0)
        a[sc + "_snow_frac"] = round(e[sc + "_snow"] / e[sc + "_valid"], 4) if e.get(sc + "_valid") else None
    G3.append(dict(a, geometry=rg.loc[k, "geometry"]))
write_vec(gpd.GeoDataFrame(G3, crs=CRS), "fig3_glaciers")
shutil.copy(os.path.join(HERE, "class_balance_glacier.csv"), os.path.join(OUT, "tables"))
shutil.copy(os.path.join(HERE, "class_balance.json"), os.path.join(OUT, "tables"))

for f in (os.path.join(TS, "ts_sla.csv"), os.path.join(TS, "ts_stats.json"), os.path.join(FIG, "fig10_ts_ref.json"),
          os.path.join(FIG, "fig6_topo_delta_fix.json"), os.path.join(HERE, "RERUN_TOPO_fix.csv"),
          os.path.join(TS, "nve_nigardsbreen_massbalance.csv")):
    if os.path.exists(f):
        shutil.copy(f, os.path.join(OUT, "tables"))
print("done", OUT)
