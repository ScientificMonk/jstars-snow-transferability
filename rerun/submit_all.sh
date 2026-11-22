#!/usr/bin/env bash
# Start every R1 re-run job. GPU jobs (U-Net) go through the RSLab queue (rs_qsub); CPU jobs run
# directly in the background (nohup). Each job is written to a small script in rerun/jobs/
# (the queue wrapper re-parses the command line, so it is submitted as `bash <script>`).
#   bash rerun/submit_all.sh                     # everything
#   ONLY=unet bash rerun/submit_all.sh           # one family: thresholds | kmeans | classical | unet
#   ONLY=unet SEEDS=99 EPOCHS=2 SCEN_ONLY=All-Year/spatial bash rerun/submit_all.sh   # smoke test
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
LOGS=$REPO/rerun/logs; JOBS=$REPO/rerun/jobs; mkdir -p "$LOGS" "$JOBS"
IMAGE=${IMAGE:-tensorflow/tensorflow:2.13.0-gpu}
ONLY=${ONLY:-all}; SEEDS=${SEEDS:-}; EPOCHS=${EPOCHS:-}; CONFIG=${CONFIG:-paper}   # CONFIG=original: original U-Net code config
FEATURES=${FEATURES:-optical}   # optical | dem | demslope (topographic variants, End-of-Summer only)
DATAV=${R1_DATA:-orig}   # orig | fix (radiometrically corrected tiles, rerun/build_fix.py)
fs=$([[ $FEATURES == optical ]] && true || echo "_$FEATURES")$([[ $DATAV == fix ]] && echo _fx || true)
if [[ -n ${SCEN_ONLY:-} ]]; then SCEN=("$SCEN_ONLY"); else
SCEN=("End-of-Summer/spatial" "End-of-Summer/temporal" "End-of-Summer/mixed"
      "All-Year/spatial" "All-Year/temporal" "All-Year/mixed"); fi
tag() { echo "$1" | tr '/' '_' | tr -d '-'; }

job() {  # name walltime body [gpu]  -- only GPU jobs go through the queue; CPU jobs run directly
  local f=$JOBS/$1.sh
  { echo "#!/usr/bin/env bash"; echo "set -uo pipefail"; echo "cd $REPO"; echo "echo \"start \$(date) on \$(hostname)\""; echo "$3";
    echo "echo \"end \$(date) exit \$?\""; } > "$f"
  if [[ ${4:-} == gpu ]]; then
    (cd "$LOGS" && rs_qsub "$1" "$2" bash "$f")    # queue writes its own log*.pbs.o into the cwd
  else
    nohup nice -n 10 bash "$f" > "$LOGS/$1.out" 2>&1 &
    echo "started $1 (pid $!)"
  fi
}
CPU="env PYTHONPATH=$REPO/.reproenv OMP_NUM_THREADS=12 R1_FEATURES=$FEATURES R1_DATA=$DATAV python3 -u"
GPU="docker run --rm --gpus all -u $(id -u):$(id -g) -e HOME=/tmp -e PYTHONUNBUFFERED=1 -e R1_FEATURES=$FEATURES -e R1_DATA=$DATAV -v /mnt/ws_share/Prashant_mnt:/mnt/ws_share/Prashant_mnt -w $REPO $IMAGE python3 -u"

[[ $ONLY == all || $ONLY == thresholds ]] && \
  job r1_thresholds 06:00:00 "$CPU rerun/run_thresholds.py > $LOGS/thresholds.log 2>&1"
[[ $ONLY == all || $ONLY == kmeans ]] && \
  job r1_kmeans 24:00:00 "$CPU rerun/run_kmeans.py --seeds ${SEEDS:-0} > $LOGS/kmeans.log 2>&1"
if [[ $ONLY == all || $ONLY == classical ]]; then
  for s in "${SCEN[@]}"; do t=$(tag "$s")
    job "r1_cls${fs}_$t" 72:00:00 "$CPU rerun/run_classical.py --scenarios $s --seeds ${SEEDS:-0} > $LOGS/classical${fs}_$t.log 2>&1"
  done
fi
if [[ $ONLY == all || $ONLY == unet ]]; then
  for s in "${SCEN[@]}"; do t=$(tag "$s")
    sfx=$([[ $CONFIG == original ]] && echo _orig || ([[ $CONFIG == snownn ]] && echo _snownn) || true)${NORM:+_$NORM}   # NORM=raw|tile overrides the input normalisation
    job "r1_unet${sfx}${fs}_$t" 48:00:00 "$GPU rerun/run_unet.py --config $CONFIG --scenarios $s --seeds ${SEEDS:-0,1,2} ${EPOCHS:+--max-epochs $EPOCHS} ${NORM:+--norm $NORM} > $LOGS/unet${sfx}${fs}_$t.log 2>&1" gpu
  done
fi
rs_qstat
