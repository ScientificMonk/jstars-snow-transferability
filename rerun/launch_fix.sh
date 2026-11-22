#!/usr/bin/env bash
# R1 re-run on the radiometrically corrected tiles (R1_DATA=fix, rerun/build_fix.py). Run from any machine with
# ssh access; each line submits on the host it names. GPU jobs: rs_qsub (FIFO per host); CPU jobs: nohup.
# Results: rerun/results_fix/, models: snowline/R1_rerun_models_fix/, logs: rerun/logs/*_fx*.
# Balanced on measured training times (minutes per run): y1, y2, y3 RTX 3090 24 GB (y3 shared with a non-queue process)
# (>= 12 GB needed for the 64-1024 All-Year mixed and the 32-512 control); itpar1/2 RTX 2070S 8 GB. Not used: y4, y5 (occupied).
set -u
R=/mnt/ws_share/Prashant_mnt/paper1_codes
on() { local h=$1; shift; ssh -o BatchMode=yes "rslab-$h" "cd $R && export R1_DATA=fix && $*"; }
S="bash rerun/submit_all.sh"
U="ONLY=unet CONFIG=original"

# ---- GPU ----------------------------------------------------------------------------------------------
# y1: All-Year mixed optical / +DEM / +DEMSLP (9 runs), End-of-Summer mixed
on y1 "$U SCEN_ONLY=All-Year/mixed $S; $U FEATURES=dem SCEN_ONLY=All-Year/mixed $S; \
       $U FEATURES=demslope SCEN_ONLY=All-Year/mixed $S; $U SCEN_ONLY=End-of-Summer/mixed $S"
# y3: End-of-Summer spatial, temporal; standardisation control (tile-standardised input); DEM+slope spatial
on y3 "$U SCEN_ONLY=End-of-Summer/spatial $S; $U SCEN_ONLY=End-of-Summer/temporal $S; \
       $U SCEN_ONLY=All-Year/spatial $S; $U SCEN_ONLY=All-Year/temporal $S; \
       $U FEATURES=demslope SCEN_ONLY=End-of-Summer/spatial $S"
# y2: standardisation control (raw input); leave-one-year-out folds
on y2 "$U NORM=raw SCEN_ONLY=All-Year/spatial $S; $U NORM=raw SCEN_ONLY=All-Year/temporal $S; \
       $U SEEDS=0 SCEN_ONLY=LOYO $S"
# itpar1: All-Year spatial (snow_nn configuration, the table value); End-of-Summer +DEM (3 scenarios)
on itpar1 "ONLY=unet CONFIG=snownn SCEN_ONLY=All-Year/spatial $S; \
           for s in End-of-Summer/spatial End-of-Summer/temporal End-of-Summer/mixed; do $U FEATURES=dem SCEN_ONLY=\$s $S; done"
# itpar2: All-Year temporal (snow_nn configuration); End-of-Summer +DEMSLP temporal, mixed; leave-one-glacier-out
on itpar2 "ONLY=unet CONFIG=snownn SCEN_ONLY=All-Year/temporal $S; \
           for s in End-of-Summer/temporal End-of-Summer/mixed; do $U FEATURES=demslope SCEN_ONLY=\$s $S; done; \
           $U SEEDS=0 SCEN_ONLY=LOGO $S"

# ---- CPU ----------------------------------------------------------------------------------------------
P="env PYTHONPATH=$R/.reproenv OMP_NUM_THREADS=8 RERUN_JOBS=8 R1_DATA=fix nice -n 10 python3 -u"
# y1: SVM / RF / GB, six scenarios (one process each)
on y1 "RERUN_JOBS=5 ONLY=classical $S"
# y2: thresholds and K-means (scenarios + folds), then SVM / RF / GB +DEMSLP (4 scenarios), then LOGO folds
on y2 "nohup bash -c '$P rerun/run_thresholds.py > rerun/logs/fx_thresholds.log 2>&1; \
       $P rerun/run_thresholds.py --scenarios folds > rerun/logs/fx_thresholds_folds.log 2>&1; \
       $P rerun/run_kmeans.py --seeds 0 > rerun/logs/fx_kmeans.log 2>&1; \
       $P rerun/run_kmeans.py --scenarios folds --seeds 0 > rerun/logs/fx_kmeans_folds.log 2>&1; \
       for s in End-of-Summer/spatial End-of-Summer/temporal End-of-Summer/mixed All-Year/mixed; do \
         R1_FEATURES=demslope $P rerun/run_classical.py --scenarios \$s; done > rerun/logs/fx_classical_demslope.log 2>&1; \
       $P rerun/run_classical.py --scenarios LOGO > rerun/logs/fx_classical_LOGO.log 2>&1' > /dev/null 2>&1 < /dev/null &"
# y3: SVM / RF / GB +DEM (4 scenarios), then LOYO folds
on y3 "nohup bash -c 'for s in End-of-Summer/spatial End-of-Summer/temporal End-of-Summer/mixed All-Year/mixed; do \
         R1_FEATURES=dem $P rerun/run_classical.py --scenarios \$s; done > rerun/logs/fx_classical_dem.log 2>&1; \
       $P rerun/run_classical.py --scenarios LOYO > rerun/logs/fx_classical_LOYO.log 2>&1' > /dev/null 2>&1 < /dev/null &"
echo "submitted"
