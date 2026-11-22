"""K-means with label-based cluster assignment (paper Sec. IV-B, Table VIII: K in {2,3,4,5}).

fit      : K-means on 1100 random valid TRAINING pixels per tile (6 bands, reflectance, no scaling),
           n_init=10, random_state=seed;
assign   : every cluster -> snow / non-snow by majority vote of the VALIDATION pixels in it;
select K : highest validation IoU;
score    : TEST split, pooled.
"""
import argparse, sys, os
import numpy as np
from sklearn.cluster import KMeans
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def run(group, scen, seed, ks=(2, 3, 4, 5), per_tile=1100):
    stem = C.SCENARIOS[(group, scen)]
    rng = np.random.default_rng(seed)
    train, val, test = (C.load_tiles(stem, s) for s in ("train", "val", "test"))
    Xtr, _ = C.sample_pixels(train, per_tile, rng)
    del train
    per_k = {}
    for K in ks:
        km = KMeans(n_clusters=K, n_init=10, random_state=seed).fit(Xtr)
        snow_votes, all_votes = np.zeros(K), np.zeros(K)
        for t in val:
            v = t["valid"]
            if not v.any():
                continue
            lab = km.predict(t["X"][v])
            all_votes += np.bincount(lab, minlength=K); snow_votes += np.bincount(lab, weights=t["y"][v], minlength=K)
        snow_clusters = np.flatnonzero(snow_votes > all_votes / 2)
        pred = lambda X, km=km, sc=snow_clusters: np.isin(km.predict(X), sc)
        per_k[K] = dict(snow_clusters=snow_clusters.tolist(), val=C.score_tiles(val, pred),
                        centroids=km.cluster_centers_.tolist(), _pred=pred)
        print(f"  K={K} val IoU={per_k[K]['val']['iou']:.4f} snow clusters={snow_clusters.tolist()}", flush=True)
    best = max(per_k, key=lambda K: per_k[K]["val"]["iou"])
    testm = C.score_tiles(test, per_k[best]["_pred"])
    for K in per_k:
        per_k[K].pop("_pred")
    C.save_result("KMeans", group, scen, seed, dict(
        params=dict(K=best, n_init=10, fit_pixels_per_tile=per_tile, fit_pixels=int(len(Xtr))),
        selection="K with max validation IoU; clusters labelled by validation majority",
        per_k={str(k): v for k, v in per_k.items()}, val=per_k[best]["val"], test=testm,
        audit_test=C.label_audit(test)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default="all")
    ap.add_argument("--seeds", default="0")
    a = ap.parse_args()
    for g, s in C.scenario_keys(a.scenarios):
        for sd in map(int, a.seeds.split(",")):
            run(g, s, sd)
