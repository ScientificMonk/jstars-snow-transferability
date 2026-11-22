"""Re-score saved models on the test sets after the R1 sample exclusion (common.EXCLUDE_SAMPLES).

Only the test split changes for End-of-Summer spatial, All-Year spatial and All-Year temporal (the excluded
sample is not in their training or validation splits), so the saved models are re-evaluated, not retrained.
The previous test metrics are kept in the result file as `test_before_exclusion`.
  classical (host, .reproenv):  PYTHONPATH=.reproenv python3 rerun/rescore.py classical
  U-Net (TF 2.13 docker):       python3 rerun/rescore.py unet
Set R1_FEATURES=dem|demslope to re-score the topographic variants.
"""
import os, sys, json, glob, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

AFFECTED = [("End-of-Summer", "spatial"), ("All-Year", "spatial"), ("All-Year", "temporal")]


def files(methods):
    for m in methods:
        for g, s in AFFECTED:
            for f in sorted(glob.glob(os.path.join(C.RESULTS, m + C.METHOD_SUFFIX, f"{g}_{s}_seed*.json"))):
                yield g, s, f


def update(f, test, extra=None):
    rec = json.load(open(f))
    if rec.get("excluded_samples") == list(C.EXCLUDE_SAMPLES):
        print("already without the excluded samples:", f); return
    rec.setdefault("test_before_exclusion", rec["test"])
    rec["test"] = test
    rec["excluded_samples"] = list(C.EXCLUDE_SAMPLES)
    rec["rescored"] = time.strftime("%Y-%m-%d %H:%M:%S")
    rec.update(extra or {})
    json.dump(rec, open(f, "w"), indent=2, default=float)
    b = rec["test_before_exclusion"]["iou"]
    print(f"{os.path.relpath(f, C.RESULTS)}: IoU {b:.4f} -> {test['iou']:.4f} ({test['iou'] - b:+.4f})", flush=True)


def classical():
    import joblib
    from run_classical import score_parallel
    cache = {}
    for g, s, f in files(["SVM", "RandomForest", "GradientBoosting"]):
        rec = json.load(open(f))
        if (g, s) not in cache:
            cache.clear(); cache[(g, s)] = C.load_tiles(C.SCENARIOS[(g, s)], "test")
        test = cache[(g, s)]
        update(f, score_parallel(joblib.load(rec["model_file"]), test), dict(audit_test=C.label_audit(test)))


def unet():
    import tensorflow as tf
    from run_unet import arrays, evaluate
    for g in tf.config.list_physical_devices("GPU"):
        tf.config.experimental.set_memory_growth(g, True)
    cache = {}
    for g, s, f in files(["UNet", "UNet_orig"]):
        rec = json.load(open(f))
        norm = rec["params"].get("norm", "tile")      # paper-config runs predate the field; they used "tile"
        if (g, s, norm) not in cache:
            cache.clear()
            te = C.load_tiles(C.SCENARIOS[(g, s)], "test")
            cache[(g, s, norm)] = (te, arrays(te, norm))
        te, (X, y, v) = cache[(g, s, norm)]
        model = tf.keras.models.load_model(rec["model_file"], compile=False)
        ev = evaluate(model, X, y, v)
        update(f, ev["pooled"], dict(test_orig_metrics=dict(pooled_all_pixels=ev["pooled_all_pixels"], iou_m=ev["iou_m"]),
                                     audit_test=C.label_audit(te)))
        tf.keras.backend.clear_session()


if __name__ == "__main__":
    {"classical": classical, "unet": unet}[sys.argv[1]]()
