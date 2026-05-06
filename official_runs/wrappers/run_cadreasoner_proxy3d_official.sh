#!/usr/bin/env bash
set -u
ROOT=/workspace/official_runs
OUT=$ROOT/results/cadreasoner_mech2d_proxy3d_official
mkdir -p "$OUT"
cd /workspace/repos/CADReasoner
source /workspace/cadenv/bin/activate
xvfb-run -a python3 test.py \
  --dataset "$ROOT/proxy3d_mech2d/cadreasoner_stl" \
  --checkpoint kulibinai/CADReasoner \
  --n_iters 1 \
  --n_samples 1 \
  --greedy true \
  --outdir "$OUT/raw_outputs" \
  > "$OUT/official_test_xvfb.log" 2>&1
