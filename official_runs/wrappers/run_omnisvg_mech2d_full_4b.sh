#!/usr/bin/env bash
set -u
ROOT=/workspace/official_runs
IN=$ROOT/preprocessed_mech2d_full/omnisvg
OUT=$ROOT/results/omnisvg_mech2d_full_official_4b
LOG=$ROOT/results/omnisvg_mech2d_full_official_4b.log
mkdir -p "$OUT"
cd /workspace/repos/OmniSVG
source /workspace/envs/omnisvg/bin/activate
python inference.py \
  --task image-to-svg \
  --input "$IN" \
  --output "$OUT/raw_outputs" \
  --model-size 4B \
  --num-candidates 2 \
  --temperature 0.1 \
  --save-all-candidates \
  > "$LOG" 2>&1
