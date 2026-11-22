"""Reviewer 3.2: do evaluated patch areas overlap?  Two tile layouts exist in the data:
  * 512x512 windows with a 256x256 evaluated centre (pad 128; end-of-summer files, Mixed-AllYear): the evaluated
    centre of tile (i, j+1) must equal this tile's window shifted by 256 px  -> stride 256, centres abut.
  * 256x256 tiles evaluated whole (Spatial-/Temporal-AllYear; attrs describe the padded glacier image): for each pair of
    horizontally/vertically adjacent tiles, search shifts s = 1..255 at which the overlapping strips are identical
    (an overlap of 256 - s px); none -> no shared pixels. Continuity across the shared edge (correlation of the last
    row/column of one tile with the first of the next, vs. with a random tile) shows the tiles abut (stride 256).
Also: (i, j) unique per sample; no sample in two subsets; no identical patch content in two subsets.
R1_DATA=fix PYTHONPATH=.reproenv python3 rerun/check_patch_overlap.py [stems...]"""
import os, sys, re, hashlib, collections
import numpy as np, h5py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

rng = np.random.default_rng(0)
stems = sys.argv[1:] or ["annual_spatial", "annual_temporal"]
for stem in stems:
    names, hashes = {}, collections.defaultdict(set)
    for sp in ("train", "val", "test"):
        tiles = collections.defaultdict(dict)
        dup = 0
        with h5py.File(os.path.join(C.DATA, f"{stem}_{sp}.hdf5"), "r") as f:
            for k in f:
                a = f[k].attrs
                m = re.match(r"(.*)_tile_(\d+)_(\d+)$", str(a.get("patch_name", k)))
                base, i, j = m.group(1), int(m.group(2)), int(m.group(3))
                X = np.asarray(f[k]["features"])[..., :6].astype(np.float32)
                ph, pw, h, w = (int(a[x]) for x in ("pad_height", "pad_width", "height", "width"))
                E = C._crop(X, ph, pw, h, w)                     # evaluated area, as in the experiments
                dup += (i, j) in tiles[base]
                tiles[base][(i, j)] = (X, E, ph, pw)
                if E.any():
                    hashes[hashlib.md5(np.ascontiguousarray(E).tobytes()).hexdigest()].add(sp)
        layout = {t[0].shape[0] for T in tiles.values() for t in T.values()}
        sizes = collections.Counter(t[1].shape[:2] for T in tiles.values() for t in T.values())
        pairs = overlap = abut = ctrl = 0
        edge_r, rand_r = [], []
        allt = [t for T in tiles.values() for t in T.values()]
        for base, T in tiles.items():
            names.setdefault(base, set()).add(sp)
            for (i, j), (X, E, ph, pw) in T.items():
                for di, dj in ((0, 1), (1, 0)):
                    nb = T.get((i + di, j + dj))
                    if nb is None:
                        continue
                    Xn, En = nb[0], nb[1]
                    if X.shape[0] == 512:                        # window layout: centre of neighbour inside window
                        r0, c0 = ph + 256 * di, pw + 256 * dj
                        A = X[r0:r0 + 256, c0:c0 + 256]; Bn = Xn[nb[2]:nb[2] + 256, nb[3]:nb[3] + 256]
                        msk = A.any(-1) & Bn.any(-1)
                        if msk.sum() < 50:
                            continue
                        pairs += 1; abut += bool(np.allclose(A[msk], Bn[msk], atol=1e-4))
                        continue
                    A, Bn = (E, En) if dj else (E.transpose(1, 0, 2), En.transpose(1, 0, 2))
                    if A.shape != Bn.shape or not (A.any() and Bn.any()):
                        continue
                    pairs += 1
                    W = A.shape[1]
                    for s in range(1, W):                        # overlap of W - s columns
                        a_, b_ = A[:, s:], Bn[:, :W - s]
                        msk = a_.any(-1) & b_.any(-1)
                        if msk.sum() >= 50 and np.allclose(a_[msk], b_[msk], atol=1e-4):
                            overlap += 1; break
                    e1, e2 = A[:, -1, 3], Bn[:, 0, 3]            # B08 along the shared edge
                    ok = (e1 > 0) & (e2 > 0)
                    if ok.sum() > 50 and e1[ok].std() > 0 and e2[ok].std() > 0:
                        edge_r.append(np.corrcoef(e1[ok], e2[ok])[0, 1])
                        R = allt[rng.integers(len(allt))][1]
                        R = R if dj else R.transpose(1, 0, 2)
                        if R.shape == A.shape:
                            e3 = R[:, 0, 3]; ok3 = ok & (e3 > 0)
                            if ok3.sum() > 50 and e3[ok3].std() > 0:
                                rand_r.append(np.corrcoef(e1[ok3], e3[ok3])[0, 1])
        line = (f"{stem:16s} {sp:5s} samples {len(tiles):3d} tiles {len(allt):4d} | stored {sorted(layout)} evaluated "
                f"{dict(sizes.most_common(2))} | duplicate (i,j) {dup} | adjacent pairs {pairs}: ")
        if 512 in layout:
            line += f"centre = neighbour at stride 256 in {abut}"
        else:
            line += (f"any shared pixels (shift 1-255) {overlap} | edge continuity r median {np.median(edge_r):.3f} "
                     f"(n={len(edge_r)}) vs random tile {np.median(rand_r):.3f}")
        print(line, flush=True)
    print(f"{stem:16s} samples in >1 subset: {sum(len(v) > 1 for v in names.values())} | "
          f"identical patch content in >1 subset: {sum(len(v) > 1 for v in hashes.values())}", flush=True)
