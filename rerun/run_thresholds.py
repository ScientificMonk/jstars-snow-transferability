"""NIR threshold and SNOMAP (paper Sec. IV-A).

NIR    : snow if B8 > tau, tau in {0.00, 0.01, ..., 1.00}, tau chosen by IoU on VALIDATION.
SNOMAP : snow if NDSI > 0.4 and B8 > t2 (R1: t1 fixed at the SNOMAP value; t2 on the 0.01 grid, chosen on VALIDATION).
Then the chosen thresholds are applied once to the TEST split.  Deterministic (no seed).

The full grid is evaluated exactly with histograms: for a value v and tau_k = k/100,
v > tau_k  <=>  ceil(100 v) - 1 >= k, so one (2-D) cumulative sum gives TP/FP/FN for every grid point.
"""
import argparse, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

GRID = np.round(np.arange(0, 101) / 100, 2)
# R1: SNOMAP uses the NDSI threshold of its definition (NDSI > 0.4, Hall et al. 1995) and selects only tau_NIR on
# validation. Within glacier outlines firn and ice also have NDSI ~0.9, so the validation IoU is flat in tau_NDSI and a
# joint grid search is ill-posed. R1_SNOMAP_NDSI=joint restores the joint (tau_NDSI, tau_NIR) search.
_nd = os.environ.get("R1_SNOMAP_NDSI", "0.4")
NDSI_FIXED = None if _nd == "joint" else float(_nd)


def _bin(v):
    return np.clip(np.ceil(np.round(v * 100, 6)) - 1, -1, 100).astype(np.int64) + 1   # 0..101


def _ndsi(X):
    g, s = X[:, C.B3].astype(np.float64), X[:, C.B11].astype(np.float64)
    d = g + s
    return np.where(d != 0, (g - s) / np.where(d != 0, d, 1), 0.0)


def _grid_counts(tiles, snomap):
    """counts per grid point: arrays tp, fp, fn of shape (101,) or (101, 101) [ndsi, nir]."""
    shape = (102, 102) if snomap else (102,)
    hs, hn = np.zeros(shape, np.int64), np.zeros(shape, np.int64)
    n_snow_total = 0
    for t in tiles:
        y = t["y"].astype(bool); v = t["valid"]
        n_snow_total += int(y.sum())
        X = t["X"][v]; yy = y[v]
        bn = _bin(X[:, C.B8])
        if snomap:
            bd = _bin(np.clip(_ndsi(X), -0.01, 1.0))
            np.add.at(hs, (bd[yy], bn[yy]), 1); np.add.at(hn, (bd[~yy], bn[~yy]), 1)
        else:
            hs += np.bincount(bn[yy], minlength=102); hn += np.bincount(bn[~yy], minlength=102)

    def above(h):  # number of pixels with bin >= k+1 (i.e. value > tau_k) for k = 0..100
        if not snomap:
            return np.cumsum(h[::-1])[::-1][1:102]
        cs = np.cumsum(np.cumsum(h[::-1, ::-1], 0), 1)[::-1, ::-1]
        return cs[1:102, 1:102]
    tp = above(hs); fp = above(hn); fn = n_snow_total - tp
    return tp, fp, fn


def run(group, scen, method):
    stem = C.SCENARIOS[(group, scen)]
    val, test = C.load_tiles(stem, "val"), C.load_tiles(stem, "test")
    snomap = method == "SNOMAP"
    tp, fp, fn = _grid_counts(val, snomap)
    iou = tp / np.maximum(tp + fp + fn, 1)
    if snomap and NDSI_FIXED is not None:          # R1: tau_NDSI fixed at the SNOMAP value, only tau_NIR selected
        kd = int(round(NDSI_FIXED * 100))
        k = (kd, int(np.argmax(iou[kd])))
    else:
        k = np.unravel_index(np.argmax(iou), iou.shape)
    if snomap:
        t_ndsi, t_nir = float(GRID[k[0]]), float(GRID[k[1]])
        pred = lambda X: (_ndsi(X) > t_ndsi) & (X[:, C.B8] > t_nir)
        params = dict(tau_ndsi=t_ndsi, tau_nir=t_nir)
    else:
        t_nir = float(GRID[k[0]])
        pred = lambda X: X[:, C.B8] > t_nir
        params = dict(tau_nir=t_nir)
    valm = C.score_tiles(val, pred); testm = C.score_tiles(test, pred)
    grid_check = float(valm["iou"] - float(iou[k]))   # histogram grid vs direct scoring, should be ~0
    if abs(grid_check) > 1e-6:
        print(f"WARNING grid/direct mismatch {grid_check:.2e}", flush=True)
    C.save_result(method, group, scen, 0, dict(
        params=params, val=valm, test=testm,
        selection=("tau_NDSI fixed at %.2f (Hall et al. 1995); tau_NIR: max IoU on validation, 0.01 grid" % NDSI_FIXED
                   if snomap and NDSI_FIXED is not None else "max IoU on validation, 0.01 grid"),
        grid_check=grid_check, val_iou_grid=iou.tolist() if not snomap else None,
        audit_val=C.label_audit(val), audit_test=C.label_audit(test)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default="all")
    ap.add_argument("--methods", default="NIR,SNOMAP")
    a = ap.parse_args()
    for g, s in C.scenario_keys(a.scenarios):
        for m in a.methods.split(","):
            run(g, s, m)
