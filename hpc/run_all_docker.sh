#!/usr/bin/env bash
# Run the FULL reproduction pipeline inside the paper's exact env image
# (sn/prashant:latest = tensorflow 2.13.0 / keras 2.13.1 / sklearn 1.2.0).
# No .reproenv needed — this image already has the pinned versions.
#
# Local (GPU optional; U-Net inference works on CPU, U-Net training wants --gpus all):
#   bash hpc/run_all_docker.sh
# HPC:
#   rs_qsub.sh paper1_all 24:00:00 bash /mnt/ws_share/Prashant_mnt/paper1_codes/hpc/run_all_docker.sh
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)     # repo root, whatever the folder is named
IMAGE=${IMAGE:-sn/prashant:latest}
GPUS=${GPUS:-}                      # set GPUS="--gpus all" for U-Net training

docker run --rm -t $GPUS \
  -v /mnt/ws_share/Prashant_mnt:/mnt/ws_share/Prashant_mnt \
  "$IMAGE" bash -lc "
    cd $REPO &&
    export PYTHONPATH=$REPO/src &&
    python scripts/harvest_metrics.py &&
    python scripts/match_to_paper.py &&
    python scripts/01_thresholds.py &&
    python scripts/03_classical.py --rerun-allyear &&
    python scripts/04_unet.py --reuse &&
    python scripts/05_build_tables.py &&
    python scripts/06_build_figures.py
  "
echo 'done — see REPRODUCTION_REPORT.md, outputs/tables/, outputs/figures/'
