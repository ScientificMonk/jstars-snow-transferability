"""U-Net, TensorFlow 2.13.  Two configurations:

--config paper (default): the setup the paper states (Sec. IV-D, Table VIII)
    5 levels {16,32,64,128,256}; 2x(3x3 conv + ReLU); dropout 0.2 in the bottleneck; Adam 1e-4; BCE; batch 16;
    per-tile channel standardisation; early stop on POOLED validation IoU (patience 15, best weights), <= 300 epochs.

--config original: the configuration of the code/models that produced the published cells
    (read from the saved .h5 model configs and the notebooks; see PROTOCOL.md):
    End-of-Summer (2024 models output/Optical/O_NN/model_save/norway_d{1,2,3}_nn.h5, notebook code/snow_nn.ipynb):
        {16..256} + BatchNorm, no dropout, hinge loss, Adam 4e-4, batch 32, raw reflectance input,
        early stop on validation loss (patience 30, best weights), <= 301 epochs.
    All-Year spatial / temporal (SO1_Paper1_ExtraExperiment/code/snowNN_12112025.ipynb, annual_only models):
        {32..512} + BatchNorm, he_normal init, dropout 0.2 at the end of every conv block with >= 64 filters,
        BCE, Adam 1e-4, batch 32, per-tile standardisation, early stop on validation mean per-tile IoU
        (iou_m, patience 50, best weights), <= 101 epochs.
    All-Year mixed (2024 model snowline_final_outputs/snowline_nn_models/sp_norway_d4_nn.h5; tuner file
        sp_norway_d4_best_hyperparameters.txt): {64..1024} + BatchNorm, dropout 0.2 at the end of every conv block,
        BCE, Adam 1e-4; batch / early stopping / input scaling as snow_nn.ipynb (32, val loss patience 30, raw).

Both: same tiles, augmentation (flips, rot90, brightness +-0.2, contrast 0.8-1.2), seeds fixed, TF op determinism.
Scoring: sigmoid > 0.5 on valid TEST pixels, pooled TP/FP/FN (the re-run's common metric).  For the original
config the original metrics are also stored: pooled over ALL pixels (snow_nn.ipynb) and the mean per-tile IoU
iou_m (snowNN_12112025.ipynb).
"""
import argparse, sys, os, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

PAPER = dict(filters=(16, 32, 64, 128, 256), bn=False, dropout="bottleneck", init="glorot_uniform", loss="binary_crossentropy",
             lr=1e-4, batch=16, norm="tile", monitor="val_iou_pooled", patience=15, max_epochs=300)
_EOS_ORIG = dict(filters=(16, 32, 64, 128, 256), bn=True, dropout="none", init="glorot_uniform", loss="hinge",
                 lr=4e-4, batch=32, norm="raw", monitor="val_loss", patience=30, max_epochs=301)
ORIGINAL = {
    ("End-of-Summer", "spatial"): _EOS_ORIG, ("End-of-Summer", "temporal"): _EOS_ORIG, ("End-of-Summer", "mixed"): _EOS_ORIG,
    ("All-Year", "spatial"): dict(filters=(32, 64, 128, 256, 512), bn=True, dropout="ge64", init="he_normal",
                                  loss="binary_crossentropy", lr=1e-4, batch=32, norm="tile", monitor="val_iou_m",
                                  patience=50, max_epochs=101),
    ("All-Year", "mixed"): dict(filters=(64, 128, 256, 512, 1024), bn=True, dropout="all", init="glorot_uniform",
                                loss="binary_crossentropy", lr=1e-4, batch=16, norm="raw", monitor="val_loss",
                                patience=30, max_epochs=301,
                                deviation="batch 16 instead of 32: batch 32 does not fit in 12 GB (RTX 3060)"),
}
ORIGINAL[("All-Year", "temporal")] = ORIGINAL[("All-Year", "spatial")]
# snow_nn.ipynb (SnowNN/annual_only_16_32_64_128, 2 Dec 2025): the code behind the original All-Year spatial/temporal
# U-Net results (pooled IoU 0.949 / 0.932). Raw reflectances, BN+ReLU blocks, dropout 0.2 after each decoder block only.
SNOWNN = dict(filters=(16, 32, 64, 128, 256), bn=True, dropout="decoder", init="glorot_uniform", loss="binary_crossentropy",
              lr=4e-4, batch=32, norm="raw", monitor="val_loss", patience=30, max_epochs=301)


def standardise(X):
    X = X.astype(np.float32).copy()
    for i in range(X.shape[-1]):
        c = X[..., i]; s = c.std()
        X[..., i] = (c - c.mean()) / s if s > 0 else c - c.mean()
    return X


def _pad(a, size=256):
    """Centre-pad tiles smaller than 256x256 with zeros (as the original _pad_to); padding is invalid."""
    h, w = a.shape[:2]
    if h >= size and w >= size:
        return a
    t, l = (size - h) // 2, (size - w) // 2
    pw = ((t, size - h - t), (l, size - w - l)) + ((0, 0),) * (a.ndim - 2)
    return np.pad(a, pw)


def arrays(tiles, norm="tile"):
    f = standardise if norm == "tile" else (lambda x: x.astype(np.float32))
    X = np.stack([_pad(f(t["X"])) for t in tiles])
    y = np.stack([_pad(t["y"]) for t in tiles])[..., None].astype(np.float32)
    v = np.stack([_pad(t["valid"]) for t in tiles])
    return X, y, v


def build(tf, cfg, in_ch=6):
    L = tf.keras.layers
    F, nlev = cfg["filters"], len(cfg["filters"])

    def block(x, f, level):
        for _ in range(2):
            x = L.Conv2D(f, 3, padding="same", kernel_initializer=cfg["init"],
                         activation=None if cfg["bn"] else "relu")(x)
            if cfg["bn"]:
                x = L.BatchNormalization()(x); x = L.Activation("relu")(x)
            if cfg["dropout"] == "bottleneck" and level == nlev - 1 and _ == 0:
                x = L.Dropout(0.2)(x)                     # paper: dropout between the two bottleneck convs
        if cfg["dropout"] == "all" or (cfg["dropout"] == "ge64" and f >= 64) or (cfg["dropout"] == "decoder" and level == -1):
            x = L.Dropout(0.2)(x)
        return x

    inp = tf.keras.Input((256, 256, in_ch)); x = inp; skips = []
    for i, f in enumerate(F[:-1]):
        x = block(x, f, i); skips.append(x); x = L.MaxPool2D(2)(x)
    x = block(x, F[-1], nlev - 1)
    for f, s in zip(reversed(F[:-1]), reversed(skips)):
        x = L.Conv2DTranspose(f, 2, strides=2, padding="same", kernel_initializer=cfg["init"])(x)
        x = L.Concatenate()([x, s])
        x = block(x, f, -1)
    out = L.Conv2D(1, 1, activation="sigmoid")(x)
    return tf.keras.Model(inp, out, name="unet")


def predict(model, X, batch=8):
    # small numpy slices: model.predict(X) copied the whole array to the GPU each call (OOM)
    return np.concatenate([model.predict_on_batch(X[i:i + batch]) for i in range(0, len(X), batch)])[..., 0]


def evaluate(model, X, y, v, loss_fn=None):
    prob = predict(model, X)
    p = prob > 0.5
    out = dict(pooled=C.metrics(C.counts(y[..., 0], p & v)),                 # common metric (valid pixels)
               pooled_all_pixels=C.metrics(C.counts(y[..., 0], p)))          # snow_nn.ipynb
    t = y[..., 0] > 0.5
    inter = (t & p).sum((1, 2)); union = t.sum((1, 2)) + p.sum((1, 2)) - inter
    eps = 1e-7
    out["iou_m"] = float(np.mean((inter + eps) / (union + eps)))              # snowNN_12112025.ipynb iou_m
    if loss_fn is not None:
        out["loss"] = float(np.mean([np.mean(loss_fn(y[i:i + 8], prob[i:i + 8, ..., None])) for i in range(0, len(X), 8)]))
    return out


def run(group, scen, seed, config, max_epochs=None, norm=None):
    import tensorflow as tf
    tf.keras.utils.set_random_seed(seed)
    tf.config.experimental.enable_op_determinism()
    for g in tf.config.list_physical_devices("GPU"):
        tf.config.experimental.set_memory_growth(g, True)
    cfg = dict({"paper": PAPER, "snownn": SNOWNN}.get(config) or ORIGINAL.get((group, scen), _EOS_ORIG if group == "Folds" else None))
    if max_epochs:
        cfg["max_epochs"] = max_epochs
    if norm:                                   # R1 diagnostic: override the input normalisation
        cfg["norm"] = norm
    stem = C.SCENARIOS[(group, scen)]
    Xtr, ytr, _ = arrays(C.load_tiles(stem, "train"), cfg["norm"])
    Xva, yva, vva = arrays(C.load_tiles(stem, "val"), cfg["norm"])
    te = C.load_tiles(stem, "test"); Xte, yte, vte = arrays(te, cfg["norm"])
    print(f"{group}/{scen} [{config}] {cfg}\n  train {Xtr.shape}, val {Xva.shape}, test {Xte.shape}", flush=True)

    def aug(x, m):
        s = tf.random.uniform((5,))
        x = tf.where(s[0] > .5, tf.image.flip_left_right(x), x); m = tf.where(s[0] > .5, tf.image.flip_left_right(m), m)
        x = tf.where(s[1] > .5, tf.image.flip_up_down(x), x); m = tf.where(s[1] > .5, tf.image.flip_up_down(m), m)
        x = tf.where(s[2] > .5, tf.image.rot90(x), x); m = tf.where(s[2] > .5, tf.image.rot90(m), m)
        o, t = x[..., :6], x[..., 6:]                 # photometric jitter on the six bands only (not DEM/slope)
        o = tf.where(s[3] > .5, o + tf.random.uniform((), -0.2, 0.2), o)
        mean = tf.reduce_mean(o, axis=[0, 1], keepdims=True)
        o = tf.where(s[4] > .5, (o - mean) * tf.random.uniform((), 0.8, 1.2) + mean, o)
        return tf.concat([o, t], axis=-1), m

    with tf.device("/CPU:0"):  # keep the training arrays in host memory
        ds0 = tf.data.Dataset.from_tensor_slices((Xtr, ytr))
    ds = (ds0.shuffle(len(Xtr), seed=seed, reshuffle_each_iteration=True)
          .map(aug, num_parallel_calls=1, deterministic=True).batch(cfg["batch"]).prefetch(2))
    model = build(tf, cfg, in_ch=Xtr.shape[-1])
    loss_fn = tf.keras.losses.get(cfg["loss"])
    model.compile(optimizer=tf.keras.optimizers.Adam(cfg["lr"]), loss=loss_fn)

    key = {"val_iou_pooled": lambda e: e["pooled"]["iou"], "val_iou_m": lambda e: e["iou_m"],
           "val_loss": lambda e: -e["loss"]}[cfg["monitor"]]
    best, best_ep, wait, hist, best_w = -np.inf, -1, 0, [], None
    t0 = time.time()
    for ep in range(1, cfg["max_epochs"] + 1):
        h = model.fit(ds, epochs=1, verbose=0)
        ev = evaluate(model, Xva, yva, vva, loss_fn)
        hist.append(dict(epoch=ep, loss=float(h.history["loss"][0]), val_loss=ev["loss"],
                         val_iou=ev["pooled"]["iou"], val_iou_m=ev["iou_m"]))
        print(f"  ep {ep:3d} loss {hist[-1]['loss']:.4f} val loss {ev['loss']:.4f} "
              f"val IoU {ev['pooled']['iou']:.4f} iou_m {ev['iou_m']:.4f}", flush=True)
        if key(ev) > best:
            best, best_ep, wait, best_w = key(ev), ep, 0, model.get_weights()
        else:
            wait += 1
            if wait >= cfg["patience"]:
                break
    model.set_weights(best_w)
    method = {"paper": "UNet", "original": "UNet_orig", "snownn": "UNet_snownn"}[config] + (f"_{norm}" if norm else "")
    os.makedirs(C.MODELS, exist_ok=True)
    mpath = os.path.join(C.MODELS, f"{method}{C.METHOD_SUFFIX}_{group}_{scen}_seed{seed}.h5")
    model.save(mpath)
    ev_va, ev_te = evaluate(model, Xva, yva, vva), evaluate(model, Xte, yte, vte)
    C.save_result(method, group, scen, seed, dict(
        config=config, params=dict(cfg, filters=list(cfg["filters"]), threshold=0.5, tf=tf.__version__),
        best_epoch=best_ep, epochs_run=len(hist), train_seconds=time.time() - t0, history=hist,
        train_tiles=int(len(Xtr)), model_file=mpath, val=ev_va["pooled"], test=ev_te["pooled"],
        test_orig_metrics=dict(pooled_all_pixels=ev_te["pooled_all_pixels"], iou_m=ev_te["iou_m"]),
        audit_test=C.label_audit(te)))
    tf.keras.backend.clear_session()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default="all")
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--config", choices=["paper", "original", "snownn"], default="paper")
    ap.add_argument("--max-epochs", type=int, default=None, help="override (default: config value)")
    ap.add_argument("--norm", choices=["tile", "raw"], default=None,
                    help="override the config's input normalisation; results go to method <UNet|UNet_orig>_<norm>")
    a = ap.parse_args()
    for g, s in C.scenario_keys(a.scenarios):
        for sd in map(int, a.seeds.split(",")):
            run(g, s, sd, a.config, a.max_epochs, a.norm)
