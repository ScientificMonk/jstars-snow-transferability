"""Radiometric check for the All-Year winter/spring scenes: annual_mixed_train tiles located in the L1C scenes
(topo_build/build_topo_annual_report.json) vs the scene DN. Fits tile = a * DN/1e4 + b on the tile centres
(10 m bands). b = 0: DN/1e4 without offset; b = -0.1 (a = 1): baseline offset applied; a != 1: other scaling.
PYTHONPATH=.reproenv python3 rerun/check_offset_annual.py"""
import os, re, json, glob
import numpy as np
import h5py, rasterio
from rasterio.windows import Window

HERE = os.path.dirname(os.path.abspath(__file__))
D = "/mnt/ws_share/Prashant_mnt/snowline/newdata_09072024/data_Norway"
SAFE = "/mnt/ws_share/Prashant_mnt/snowline/data/L1C_CDSE_R1/safe_parts"
rep = json.load(open(os.path.join(HERE, "topo_build", "build_topo_annual_report.json")))["located"]
S, M = 256, 128
done = set()
with h5py.File(os.path.join(D, "annual_mixed_train.hdf5"), "r") as f:
    names = {str(f[k].attrs.get("patch_name", k)): k for k in f}
    for base, info in sorted(rep.items()):
        date = base[:8]
        if date in done:
            continue
        r0, c0 = info["offset_rc"]
        keys = [(n, k) for n, k in names.items() if n.startswith(base + "_tile_")]
        hits = glob.glob(os.path.join(SAFE, "*", info["scene"]))
        if not keys or not hits:
            continue
        scene_dir = os.path.dirname(hits[0])
        out = []
        for bi, b in enumerate(["B02", "B03", "B04", "B08"]):
            jp = glob.glob(os.path.join(scene_dir, f"*_{b}.jp2"))[0]
            xs, ds = [], []
            with rasterio.open(jp) as src:
                for n, k in keys[:8]:
                    i, j = map(int, re.search(r"_tile_(\d+)_(\d+)", n).groups())
                    X = np.asarray(f[k]["features"])[M:M + S, M:M + S, bi].astype(np.float64)
                    dn = src.read(1, window=Window(c0 + j * S, r0 + i * S, S, S), boundless=True, fill_value=0).astype(np.float64)
                    ok = (X != 0) & (dn > 0)
                    xs.append(X[ok]); ds.append(dn[ok] / 1e4)
            x, d = np.concatenate(xs), np.concatenate(ds)
            if len(x) > 200:
                a, bb = np.polyfit(d, x, 1); r = np.corrcoef(d, x)[0, 1]
                out.append(f"{b}: a={a:.3f} b={bb:+.3f} r={r:.3f}")
        if out:
            print(date, info["scene"][:6], " | ".join(out), flush=True)
            done.add(date)
