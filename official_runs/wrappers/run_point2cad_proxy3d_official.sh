#!/usr/bin/env bash
set -u
ROOT=/workspace/official_runs
OUT=$ROOT/results/point2cad_mech2d_proxy3d_official
mkdir -p "$OUT/logs" "$OUT/raw_outputs"
cd /workspace/repos/point2cad
source /workspace/cadenv/bin/activate
for f in $ROOT/proxy3d_mech2d/point2cad_xyzc/*.xyzc; do
  stem=$(basename "$f" .xyzc)
  python -m point2cad.main --path_in "$f" --path_out "$OUT/raw_outputs/$stem" --surfaces_multiprocessing 0 --max_parallel_surfaces 1 > "$OUT/logs/$stem.log" 2>&1 || true
done
