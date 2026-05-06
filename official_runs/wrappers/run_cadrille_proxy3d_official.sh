#!/usr/bin/env bash
set -u
ROOT=/workspace/official_runs
OUT=$ROOT/results/cadrille_mech2d_proxy3d_official
PYOUT=$OUT/raw_outputs
LOG=$OUT/official_test.log
rm -rf "$PYOUT"
mkdir -p "$PYOUT" "$OUT"
cd /workspace/repos/cadrille
source /workspace/envs/cadrille/bin/activate
python test.py \
  --data-path "$ROOT/proxy3d_mech2d/cadrille_data" \
  --split deepcad_test_mesh \
  --mode pc \
  --checkpoint-path maksimko123/cadrille \
  --py-path "$PYOUT" \
  > "$LOG" 2>&1
