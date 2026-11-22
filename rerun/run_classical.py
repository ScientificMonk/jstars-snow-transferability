"""SVM (RBF), Random Forest, Gradient Boosting (paper Sec. IV-C, final configurations of Table VIII).

Training pixels : 1100 random valid pixels per TRAINING tile (the original code's sampling), seed-fixed.
SVM             : StandardScaler + SVC(rbf, C=200, gamma='scale', class_weight='balanced'), fitted on a
                  10 % stratified subset of those pixels (as the original code kept the subset-trained SVM
                  when the refit set exceeded 200 000 pixels);
Random Forest   : 100 trees, max_depth=None, min_samples_leaf=1;
Gradient Boost. : learning_rate=0.01, 5000 stages, max_depth=3.
Hyper-parameters are the paper's selected values; the grid search is not repeated (see PROTOCOL.md).
Scored on all valid TEST pixels, pooled.  Models are saved outside git (common.MODELS).
"""
import argparse, sys, os, time
import numpy as np
import joblib
from joblib import Parallel, delayed
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

N_JOBS = int(os.environ.get("RERUN_JOBS", "12"))


def make(name, seed):
    if name == "SVM":
        return Pipeline([("scaler", StandardScaler()),
                         ("svc", SVC(kernel="rbf", C=200, gamma="scale", class_weight="balanced", random_state=seed))])
    if name == "RandomForest":
        return RandomForestClassifier(n_estimators=100, max_depth=None, min_samples_leaf=1, n_jobs=N_JOBS, random_state=seed)
    if name == "GradientBoosting":
        return GradientBoostingClassifier(learning_rate=0.01, n_estimators=5000, max_depth=3, random_state=seed)
    raise ValueError(name)


def _predict_chunked(model, X, chunk=200_000):
    return np.concatenate([model.predict(X[i:i + chunk]) for i in range(0, len(X), chunk)]).astype(bool)


def score_parallel(model, tiles):
    """Tile-parallel prediction (SVM/GB predict is single-threaded)."""
    if isinstance(model, RandomForestClassifier):
        return C.score_tiles(tiles, lambda X: _predict_chunked(model, X))
    def one(t):
        p = np.zeros(t["y"].shape, bool)
        if t["valid"].any():
            p[t["valid"]] = _predict_chunked(model, t["X"][t["valid"]])
        return C.counts(t["y"], p)
    cs = Parallel(n_jobs=N_JOBS)(delayed(one)(t) for t in tiles)
    return C.metrics(np.sum(cs, axis=0))


def run(group, scen, methods, seed, per_tile=1100, svm_fraction=0.10):
    stem = C.SCENARIOS[(group, scen)]
    rng = np.random.default_rng(seed)
    train = C.load_tiles(stem, "train")
    X, y = C.sample_pixels(train, per_tile, rng)
    del train
    val, test = C.load_tiles(stem, "val"), C.load_tiles(stem, "test")
    for m in methods:
        Xf, yf = X, y
        if m == "SVM":
            Xf, _, yf, _ = train_test_split(X, y, train_size=svm_fraction, stratify=y, random_state=seed)
        t0 = time.time()
        model = make(m, seed).fit(Xf, yf)
        fit_s = time.time() - t0
        os.makedirs(C.MODELS, exist_ok=True)
        mpath = os.path.join(C.MODELS, f"{m}{C.METHOD_SUFFIX}_{group}_{scen}_seed{seed}.joblib")
        joblib.dump(model, mpath)
        t0 = time.time()
        valm, testm = score_parallel(model, val), score_parallel(model, test)
        extra = {}
        if m == "SVM":
            extra["n_support_vectors"] = int(model.named_steps["svc"].n_support_.sum())
        C.save_result(m, group, scen, seed, dict(
            params=model.get_params(deep=False) if m != "SVM" else dict(C=200, gamma="scale", class_weight="balanced", scaler=True),
            train_pixels=int(len(yf)), train_snow_fraction=float(yf.mean()), fit_seconds=fit_s,
            predict_seconds=time.time() - t0, model_file=mpath, val=valm, test=testm,
            audit_test=C.label_audit(test), **extra))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default="all")
    ap.add_argument("--methods", default="RandomForest,SVM,GradientBoosting")
    ap.add_argument("--seeds", default="0")
    a = ap.parse_args()
    for g, s in C.scenario_keys(a.scenarios):
        for sd in map(int, a.seeds.split(",")):
            run(g, s, a.methods.split(","), sd)
