#!/bin/bash
# R1: re-run SNOMAP with tau_NDSI fixed at 0.4 (six scenarios, twelve folds), re-score it per sample, rebuild summaries.
# Host (CPU): bash rerun/rerun_snomap_r1.sh   (from the repository root)
set -e
export R1_DATA=fix PYTHONPATH=.reproenv
cd /mnt/ws_share/Prashant_mnt/paper1_codes
echo "== SNOMAP scenarios";  python3 -u rerun/run_thresholds.py --scenarios all   --methods SNOMAP
echo "== SNOMAP folds";      python3 -u rerun/run_thresholds.py --scenarios folds --methods SNOMAP
echo "== per sample";        R1_PS_METHODS=SNOMAP python3 -u rerun/per_sample_eval.py classical
echo "== summaries"
for f in RERUN_REPORT RERUN_FOLDS; do for e in csv md; do cp -a rerun/$f.$e rerun/$f.$e.keep_orig; done; done
python3 -u rerun/compare.py
python3 -u rerun/compare_folds.py
for f in RERUN_REPORT RERUN_FOLDS; do for e in csv md; do mv rerun/$f.$e rerun/${f}_fix.$e; mv rerun/$f.$e.keep_orig rerun/$f.$e; done; done
python3 -u rerun/persample_summary.py
echo "== done"
