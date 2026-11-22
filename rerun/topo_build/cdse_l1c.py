"""
Sentinel-2 L1C from the Copernicus Data Space Ecosystem (CDSE) for the 13 Paper-1 glaciers.

  python3 cdse_l1c.py list      [--summer 2016 2025]   # public catalogue search, no login
  python3 cdse_l1c.py download  [--summer 2016 2025]   # needs YOUR CDSE login (prompted, or env vars)
  python3 cdse_l1c.py process   [--summer 2016 2025]   # no login; writes the per-glacier GeoTIFFs + QA

Login: set CDSE_USERNAME / CDSE_PASSWORD in your own shell, or type them at the prompt.
       They are only sent to identity.dataspace.copernicus.eu and are never written to disk.

What it does
  download : for each product, fetches only MTD_MSIL1C.xml and the six band files B02 B03 B04 B08 B11 B12
             (about 250-350 MB instead of the ~900 MB SAFE zip).
  process  : for each glacier and product
             - grid  = the EXACT grid (CRS, transform, size) of the existing label of that glacier and tile in
                       snowline/data/perglacier_image_label/norway/label/  ->  pixel-aligned with the labels;
             - 10 m bands read directly; B11/B12 (20 m) read on the 10 m grid by nearest neighbour
               (each 20 m pixel -> 2x2 10 m pixels, the same as the SNAP resampling used for the paper);
             - TOA reflectance = (DN + RADIO_ADD_OFFSET) / QUANTIFICATION_VALUE from the product metadata
               (offset = -1000 for baseline >= 04.00, 0 before) ;  DN == 0 -> no data;
             - pixels outside the RGI 7.0 outline -> -9999 (nodata);
             - QA: data fraction, SWIR1 1st percentile, and, if an original image of that glacier/date/tile
               exists, its correlation and sub-pixel shift against the new image (alignment check).
"""
import os, sys, csv, json, time, glob, getpass, argparse, urllib.parse
import xml.etree.ElementTree as ET
import numpy as np
import requests

ROOT = "/mnt/ws_share/Prashant_mnt/snowline/data/L1C_CDSE_R1"
LABELS = "/mnt/ws_share/Prashant_mnt/snowline/data/perglacier_image_label/norway/label"
OLD_IMAGES = "/mnt/ws_share/Prashant_mnt/snowline/data/perglacier_image_label/norway/image"
RGI7 = "/mnt/ws_share/Prashant_mnt/data_global/rgi_v7/RGI2000-v7.0-G-08_scandinavia/RGI2000_v7_0_G_08_scandinavia.shp"
CATALOGUE = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
DOWNLOAD = "https://download.dataspace.copernicus.eu/odata/v1/Products"
TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
TILES = ["T32VLP", "T32VMP"]
BANDS = ["B02", "B03", "B04", "B08", "B11", "B12"]
BAND_INDEX = {"B01": 0, "B02": 1, "B03": 2, "B04": 3, "B05": 4, "B06": 5, "B07": 6, "B08": 7, "B8A": 8,
              "B09": 9, "B10": 10, "B11": 11, "B12": 12}
NODATA = -9999.0
GLACIERS = {"01968": "Tunsbergdalsbreen", "01989": "Nigardsbreen", "02011": "Austdalsbreen",
            "02322": "Austerdalsbreen", "02085": "Holaabreen_A", "03218": "Holaabreen_B", "03243": "Holaabreen_C",
            "03172": "Juvfonne", "03336": "Hellstugubreen", "03316": "Vestre_Memurubreen",
            "03318": "Austre_Memurubreen", "03319": "Memurubreen_Oe_A", "03320": "Memurubreen_Oe_B"}
REFERENCE_DATES = """2017-02-08 2017-02-11 2017-03-03 2017-08-22 2018-07-26 2018-11-18 2018-11-20
2019-01-21 2019-02-05 2019-04-22 2019-08-02 2019-08-05 2019-08-27 2019-11-15 2020-08-26
2021-01-03 2021-01-13 2021-02-04 2021-02-05 2021-07-22 2021-08-26 2021-08-28
2022-08-31 2022-11-17 2022-12-04""".split()


# ----------------------------------------------------------------------------------------- catalogue
def search(start, end, tile):
    flt = (f"Collection/Name eq 'SENTINEL-2' and contains(Name,'MSIL1C') and contains(Name,'{tile}') "
           f"and ContentDate/Start ge {start}T00:00:00.000Z and ContentDate/Start lt {end}T23:59:59.999Z")
    out, url = [], CATALOGUE + "?" + urllib.parse.urlencode({"$filter": flt, "$top": 200, "$expand": "Attributes"})
    while url:
        r = requests.get(url, timeout=120); r.raise_for_status(); j = r.json()
        out += j["value"]; url = j.get("@odata.nextLink")
    return out


def attr(p, name):
    for a in p.get("Attributes", []):
        if a["Name"] == name:
            return a["Value"]


def list_products(args):
    rows = []
    if args.summer:
        y0, y1 = args.summer
        spans = [(f"{y}-07-15", f"{y}-09-30", TILES) for y in range(y0, y1 + 1)]
    elif getattr(args, "products", None):   # CSV with columns date (YYYY-MM-DD), tile
        with open(args.products) as fh:
            spans = [(r["date"], r["date"], [r["tile"]]) for r in csv.DictReader(fh)]
    else:
        spans = [(d, d, TILES) for d in REFERENCE_DATES]
    for s, e, tiles in spans:
        for t in tiles:
            for p in search(s, e, t):
                n = p["Name"]
                rows.append(dict(date=n.split("_")[2][:4] + "-" + n.split("_")[2][4:6] + "-" + n.split("_")[2][6:8],
                                 tile=t, baseline=n.split("_")[3], name=n, id=p["Id"],
                                 tile_cloud=attr(p, "cloudCover"), size_mb=round(p.get("ContentLength", 0) / 1e6)))
    # if the same date/tile has several products (split datatakes / duplicate generations),
    # keep the largest one = the one covering most of the tile
    best = {}
    for r in rows:
        k = (r["date"], r["tile"])
        if k not in best or r["size_mb"] > best[k]["size_mb"]:
            best[k] = r
    rows = sorted(best.values(), key=lambda r: (r["date"], r["tile"]))
    if args.summer:  # drop scenes that are nearly fully cloudy at tile level (cheap pre-filter)
        rows = [r for r in rows if r["tile_cloud"] is None or float(r["tile_cloud"]) <= args.max_tile_cloud]
    path = manifest_path(args)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} products -> {path}  (~{sum(r['size_mb'] for r in rows) * 0.33 / 1000:.0f} GB of band files)")


def manifest_path(args, clear=None):
    base = ("summer_manifest" if args.summer else
            os.path.splitext(os.path.basename(args.products))[0] + "_manifest" if getattr(args, "products", None)
            else "reference_manifest")
    if clear is None:
        clear = getattr(args, "clear", False)
    return os.path.join(ROOT, base + ("_clear.csv" if clear else ".csv"))


def read_manifest(args, clear=None):
    with open(manifest_path(args, clear)) as f:
        return list(csv.DictReader(f))


# ----------------------------------------------------------------------------------------- download
class Session:
    def __init__(self):
        self.user = os.environ.get("CDSE_USERNAME") or input("CDSE username (e-mail): ")
        self._pw = os.environ.get("CDSE_PASSWORD") or getpass.getpass("CDSE password: ")
        self.s = requests.Session(); self.exp = 0; self.tok = None

    def token(self):
        if time.time() > self.exp - 60:
            r = requests.post(TOKEN_URL, timeout=60, data={"client_id": "cdse-public", "grant_type": "password",
                                                           "username": self.user.strip(), "password": self._pw})
            if r.status_code != 200:
                try:
                    why = r.json().get("error_description") or r.json().get("error")
                except Exception:
                    why = r.text[:200]
                sys.exit(f"CDSE LOGIN REJECTED (HTTP {r.status_code}): {why}\n"
                         f"  username used: {self.user.strip()!r}\n"
                         f"  -> check the e-mail spelling / reset the password at https://identity.dataspace.copernicus.eu")
            j = r.json()
            self.tok = j["access_token"]; self.exp = time.time() + j.get("expires_in", 600)
        return self.tok

    def get(self, url, stream=False):
        for attempt in range(5):
            h = {"Authorization": f"Bearer {self.token()}"}
            r = self.s.get(url, headers=h, allow_redirects=False, stream=stream, timeout=300)
            while r.status_code in (301, 302, 303, 307, 308):          # keep the token across redirects
                r = self.s.get(r.headers["Location"], headers=h, allow_redirects=False, stream=stream, timeout=300)
            if r.status_code == 200:
                return r
            time.sleep(5 * (attempt + 1))
        r.raise_for_status()


def nodes(sess, pid, path):
    url = f"{DOWNLOAD}({pid})/" + "/".join(f"Nodes({p})" for p in path) + "/Nodes"
    return [n["Name"] for n in sess.get(url).json()["result"]]


def fetch_node(sess, pid, path, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return
    url = f"{DOWNLOAD}({pid})/" + "/".join(f"Nodes({p})" for p in path) + "/$value"
    tmp = dest + ".part"
    with sess.get(url, stream=True) as r, open(tmp, "wb") as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
    os.replace(tmp, dest)


def download(args):
    sess = Session()
    rows = read_manifest(args)
    for i, r in enumerate(rows, 1):
        safe = r["name"] if r["name"].endswith(".SAFE") else r["name"] + ".SAFE"
        out = os.path.join(ROOT, "safe_parts", safe); os.makedirs(out, exist_ok=True)
        try:
            fetch_node(sess, r["id"], [safe, "MTD_MSIL1C.xml"], os.path.join(out, "MTD_MSIL1C.xml"))
            gran = nodes(sess, r["id"], [safe, "GRANULE"])[0]
            files = nodes(sess, r["id"], [safe, "GRANULE", gran, "IMG_DATA"])
            for b in BANDS:
                fn = next(f for f in files if f.endswith(f"_{b}.jp2"))
                fetch_node(sess, r["id"], [safe, "GRANULE", gran, "IMG_DATA", fn], os.path.join(out, fn))
            print(f"[{i}/{len(rows)}] ok   {safe}", flush=True)
        except Exception as e:
            print(f"[{i}/{len(rows)}] FAIL {safe}: {str(e)[:200]}", flush=True)


# ----------------------------------------------------------------------------------------- cloud check
def footprint(pid):
    """Acquired-data footprint of a product (public catalogue), as a shapely geometry in EPSG:32632."""
    from shapely.geometry import shape
    from shapely.ops import transform
    from pyproj import Transformer
    r = requests.get(f"{CATALOGUE}({pid})", timeout=120); r.raise_for_status()
    g = shape(r.json()["GeoFootprint"])
    tr = Transformer.from_crs(4326, 32632, always_xy=True).transform
    return transform(tr, g)


def cloudcheck(args):
    """Per-glacier cloud and coverage from the L1C cloud mask (MSK_CLASSI_B00, 60 m) -> *_cloud.csv,
    and a *_manifest_clear.csv with the products where >=1 glacier is fully covered and clear."""
    import rasterio
    from rasterio.windows import from_bounds
    from rasterio.enums import Resampling
    from rasterio.features import rasterize
    sess = Session()
    grids = glacier_grids(); masks = rgi_masks(grids)
    rows = read_manifest(args, clear=False)
    out, keep = [], []
    for i, r in enumerate(rows, 1):
        safe = r["name"] if r["name"].endswith(".SAFE") else r["name"] + ".SAFE"
        sdir = os.path.join(ROOT, "safe_parts", safe); os.makedirs(sdir, exist_ok=True)
        try:
            gran = nodes(sess, r["id"], [safe, "GRANULE"])[0]
            qi = nodes(sess, r["id"], [safe, "GRANULE", gran, "QI_DATA"])
            fn = next(f for f in qi if f.startswith("MSK_CLASSI") and f.endswith(".jp2"))
            dest = os.path.join(sdir, fn)
            fetch_node(sess, r["id"], [safe, "GRANULE", gran, "QI_DATA", fn], dest)
            fp = footprint(r["id"])
        except Exception as e:
            print(f"[{i}/{len(rows)}] FAIL {safe}: {str(e)[:200]}", flush=True); continue
        good = []
        with rasterio.open(dest) as s:
            for (rid, tile), gr in grids.items():
                if tile != r["tile"]:
                    continue
                inside = masks[(rid, tile)]; n_in = int(inside.sum())
                left, top = gr["transform"].c, gr["transform"].f
                w = from_bounds(left, top - 10 * gr["height"], left + 10 * gr["width"], top, transform=s.transform)
                m = s.read([1, 2], window=w, out_shape=(2, gr["height"], gr["width"]), boundless=True,
                           fill_value=0, resampling=Resampling.nearest)
                cov = rasterize([(fp, 1)], out_shape=(gr["height"], gr["width"]), transform=gr["transform"],
                                fill=0, dtype="uint8").astype(bool) & inside
                cloudy = ((m[0] > 0) | (m[1] > 0)) & cov
                rec = dict(date=r["date"], tile=tile, rgi_id=rid, glacier=GLACIERS[rid[-5:]], product=safe,
                           tile_cloud=r.get("tile_cloud"),
                           coverage=round(cov.sum() / n_in, 4) if n_in else 0,
                           cloud=round(cloudy.sum() / cov.sum(), 4) if cov.sum() else None)
                rec["clear"] = bool(rec["coverage"] >= args.min_coverage and rec["cloud"] is not None
                                    and rec["cloud"] <= args.max_glacier_cloud / 100)
                out.append(rec)
                if rec["clear"]:
                    good.append(rec["glacier"])
        if good:
            keep.append(r)
        print(f"[{i}/{len(rows)}] {r['date']} {r['tile']} clear: {len(good)} glaciers {good}", flush=True)
    sub = "summer_2016_2025" if args.summer else "reference_dates"
    with open(os.path.join(ROOT, f"{sub}_cloud.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    with open(manifest_path(args, clear=True), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(keep)
    print(f"{len(keep)}/{len(rows)} products have >=1 clear glacier (cloud <= {args.max_glacier_cloud}%, "
          f"coverage >= {args.min_coverage:.0%}) -> {manifest_path(args, clear=True)}  "
          f"(~{sum(int(r['size_mb']) for r in keep) * 0.33 / 1000:.0f} GB of band files)")


# ----------------------------------------------------------------------------------------- process
def radiometry(mtd):
    root = ET.parse(mtd).getroot()
    q = float(next(e.text for e in root.iter() if e.tag.endswith("QUANTIFICATION_VALUE")))
    off = {b: 0.0 for b in BANDS}
    for e in root.iter():
        if e.tag.endswith("RADIO_ADD_OFFSET"):
            bid = int(e.attrib["band_id"])
            for b in BANDS:
                if BAND_INDEX[b] == bid:
                    off[b] = float(e.text)
    return q, off


def glacier_grids():
    """One grid per (glacier, tile), taken from the existing labels -> exact pixel alignment."""
    import rasterio
    grids = {}
    for f in sorted(glob.glob(os.path.join(LABELS, "*.tif"))):
        b = os.path.basename(f)                       # RGI2000-v7.0-G-08-01989_Nigardsbreen_2017-08-22_T32VLP.tif
        rid = b.split("_")[0]; tile = b[:-4].split("_")[-1]
        key = (rid, tile)
        if key in grids:
            continue
        with rasterio.open(f) as s:
            grids[key] = dict(crs=s.crs, transform=s.transform, width=s.width, height=s.height)
    return grids


def rgi_masks(grids):
    import geopandas as gpd
    from rasterio.features import rasterize
    g = gpd.read_file(RGI7)
    g = g[g.rgi_id.str[-5:].isin(GLACIERS)].to_crs(32632)
    masks = {}
    for (rid, tile), gr in grids.items():
        geom = g[g.rgi_id == rid].geometry.values
        masks[(rid, tile)] = rasterize([(x, 1) for x in geom], out_shape=(gr["height"], gr["width"]),
                                       transform=gr["transform"], fill=0, dtype="uint8").astype(bool)
    return masks


def shift_check(new_nir, rid, date, tile):
    """Correlation and sub-pixel shift of NIR against the ORIGINAL image used for labelling (if any)."""
    import rasterio
    olds = glob.glob(os.path.join(OLD_IMAGES, f"{rid}_*_{date}_{tile}.tif"))
    if not olds:
        return None, None, None
    with rasterio.open(olds[0]) as s:
        a = s.read(4).astype(float)
    m = (a > 0) & np.isfinite(a) & (new_nir > NODATA + 1)
    if m.sum() < 200:
        return None, None, None
    r0 = float(np.corrcoef(a[m], new_nir[m])[0, 1])
    try:
        from skimage.registration import phase_cross_correlation
        A = np.where(m, a - a[m].mean(), 0); N = np.where(m, new_nir - new_nir[m].mean(), 0)
        sh = phase_cross_correlation(A, N, upsample_factor=20)[0]
        return r0, float(sh[0]), float(sh[1])
    except Exception:
        return r0, None, None


def process(args):
    import rasterio
    from rasterio.windows import from_bounds
    from rasterio.enums import Resampling
    grids = glacier_grids(); masks = rgi_masks(grids)
    sub = "summer_2016_2025" if args.summer else "reference_dates"
    outdir = os.path.join(ROOT, sub); os.makedirs(outdir, exist_ok=True)
    qa = []
    for r in read_manifest(args):
        safe = r["name"] if r["name"].endswith(".SAFE") else r["name"] + ".SAFE"
        sdir = os.path.join(ROOT, "safe_parts", safe)
        mtd = os.path.join(sdir, "MTD_MSIL1C.xml")
        jp2 = {b: (glob.glob(os.path.join(sdir, f"*_{b}.jp2")) or [None])[0] for b in BANDS}
        if not os.path.exists(mtd) or None in jp2.values():
            qa.append(dict(date=r["date"], tile=r["tile"], product=safe, status="not_downloaded")); continue
        q, off = radiometry(mtd)
        srcs = {b: rasterio.open(jp2[b]) for b in BANDS}
        for (rid, tile), gr in grids.items():
            if tile != r["tile"]:
                continue
            name = GLACIERS[rid[-5:]]
            fn = f"{rid}_{name}_{r['date']}_{tile}_L1C.tif"
            stack = np.full((6, gr["height"], gr["width"]), NODATA, dtype="float32")
            for i, b in enumerate(BANDS):
                s = srcs[b]
                left, top = gr["transform"].c, gr["transform"].f
                right, bottom = left + 10 * gr["width"], top - 10 * gr["height"]
                w = from_bounds(left, bottom, right, top, transform=s.transform)
                dn = s.read(1, window=w, out_shape=(gr["height"], gr["width"]), boundless=True, fill_value=0,
                            resampling=Resampling.nearest).astype("float32")
                refl = (dn + off[b]) / q
                stack[i] = np.where(dn > 0, refl, NODATA)
            inside = masks[(rid, tile)]
            valid = inside & (stack[3] > NODATA + 1)
            n_in = int(inside.sum())
            rec = dict(date=r["date"], tile=tile, rgi_id=rid, glacier=name, product=safe, baseline=r["baseline"],
                       offset_applied=off["B11"], glacier_px=n_in,
                       data_frac=round(valid.sum() / n_in, 4) if n_in else 0, file=fn)
            if not valid.any():
                rec["status"] = "no_data_over_glacier"; qa.append(rec); continue
            rec["b11_p1"] = round(float(np.percentile(stack[4][valid], 1)), 4)
            rr, dy, dx = shift_check(np.where(inside, stack[3], NODATA), rid, r["date"], tile)
            rec.update(r_vs_original=None if rr is None else round(rr, 4),
                       shift_rows=None if dy is None else round(dy, 2), shift_cols=None if dx is None else round(dx, 2))
            stack[:, ~inside] = NODATA
            with rasterio.open(os.path.join(outdir, fn), "w", driver="GTiff", height=gr["height"], width=gr["width"],
                               count=6, dtype="float32", crs=gr["crs"], transform=gr["transform"], nodata=NODATA,
                               compress="deflate", predictor=3, tiled=True) as dst:
                dst.write(stack)
                for i, b in enumerate(BANDS, 1):
                    dst.set_band_description(i, b)
                dst.update_tags(PRODUCT=safe, LEVEL="L1C", UNITS="TOA reflectance", OUTLINE="RGI 7.0",
                                OFFSET_APPLIED=str(off), QUANTIFICATION=str(q), B11_B12="20 m -> 10 m nearest")
            rec["status"] = "ok"; qa.append(rec)
        for s in srcs.values():
            s.close()
        print("processed", safe, flush=True)
    keys = ["date", "tile", "rgi_id", "glacier", "status", "glacier_px", "data_frac", "b11_p1", "r_vs_original",
            "shift_rows", "shift_cols", "baseline", "offset_applied", "product", "file"]
    with open(os.path.join(ROOT, f"{sub}_qa.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore"); w.writeheader(); w.writerows(qa)
    print(len(qa), "glacier-products ->", os.path.join(ROOT, f"{sub}_qa.csv"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["check", "list", "cloudcheck", "download", "process"])
    ap.add_argument("--summer", nargs=2, type=int, metavar=("Y0", "Y1"))
    ap.add_argument("--max-tile-cloud", type=float, default=70.0)
    ap.add_argument("--max-glacier-cloud", type=float, default=10.0, help="percent cloud inside the RGI outline")
    ap.add_argument("--min-coverage", type=float, default=0.99, help="fraction of the outline with acquired data")
    ap.add_argument("--products", help="CSV (date,tile): list/download exactly these products")
    ap.add_argument("--clear", action="store_true", help="download/process only the cloudcheck-selected products")
    a = ap.parse_args()
    def check(_):
        Session().token(); print("CDSE login OK")
    {"check": check, "list": list_products, "cloudcheck": cloudcheck, "download": download,
     "process": process}[a.step](a)
