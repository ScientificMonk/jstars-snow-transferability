"""Display helpers for the Nigardsbreen time-series map (Fig. 8 and its GIS export).

display_mask: removes predicted snow patches and fills non-snow holes smaller than MIN_PX pixels (100 px = 1 ha),
              so the map shows the snowline rather than isolated pixels; the SLA values are computed from the
              full prediction (ts_unet.py) and are not affected.
map_window:   row/column window around all years' snowlines (plus margin), used for the zoomed panels."""
import numpy as np
from scipy.ndimage import label

MIN_PX = 100
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)


def _drop_small(mask, min_px):
    lab, n = label(mask, structure=CROSS)
    if n == 0:
        return mask
    size = np.bincount(lab.ravel())
    keep = size >= min_px; keep[0] = False
    return keep[lab]


def display_mask(snow, valid, min_px=MIN_PX):
    s = _drop_small(snow & valid, min_px)
    holes = valid & ~s
    return valid & ~_drop_small(holes, min_px) | s


def map_window(lines, shape, margin=25):
    """lines: iterable of bool arrays (snowline pixels). -> r0, r1, c0, c1"""
    acc = np.zeros(shape, bool)
    for l in lines:
        acc |= l
    rr, cc = np.where(acc)
    return (max(rr.min() - margin, 0), min(rr.max() + margin + 1, shape[0]),
            max(cc.min() - margin, 0), min(cc.max() + margin + 1, shape[1]))
