#!/usr/bin/env bash
# GPU re-run of the U-Net cells (optional). U-Net was TensorFlow 2.13 / Keras 2.13.1 and
# needs a GPU + the TF container; this box has neither, so U-Net table values default to
# the saved report outputs. Submit this on the RSLab HPC to re-run instead.
#
#   rs_qsub.sh paper1_unet 24:00:00 bash /mnt/ws_share/Prashant_mnt/paper1_codes/hpc/stage_unet.sh
#
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)     # repo root, whatever the folder is named
# sn/prashant:latest is the paper's exact env: tensorflow 2.13.0, keras 2.13.1, sklearn 1.2.0
# (loads both the U-Net .h5 and the ML .pkl models). Override via first arg or IMAGE=.
IMAGE=${1:-${IMAGE:-sn/prashant:latest}}

# Reuse saved 2024 U-Net .h5 models (End-of-Summer + all-year mixed) for inference, and/or
# retrain All-Year spatial/temporal on annual_* — implemented in src/paper1/unet.py.
docker run --rm -t --gpus all \
  -v /mnt/ws_share/Prashant_mnt:/mnt/ws_share/Prashant_mnt \
  "$IMAGE" bash -lc "
    cd $REPO &&
    PYTHONPATH=$REPO/src python3 scripts/04_unet.py --reuse --rerun-allyear
  "
echo "U-Net cells written to outputs/regenerated/; re-run scripts/05_build_tables.py to fold in."
