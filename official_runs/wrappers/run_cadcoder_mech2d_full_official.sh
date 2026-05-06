#!/usr/bin/env bash
set -u
ROOT=/workspace/official_runs
REPO=/workspace/repos/CAD-Coder
MODEL=/workspace/models/cad_coder/models--CADCODER--CAD-Coder/snapshots/ff60c11d60e839c1da2c4fe445129df7dd89773e
SPLIT=mech2d_clean_cadcoder
LOGDIR=$ROOT/results/cad_coder_mech2d_full_official/logs
mkdir -p "$LOGDIR" "$ROOT/results/cad_coder_mech2d_full_official"
cp $ROOT/preprocessed_mech2d_full/cad_coder/*_cadcoder_input.png "$REPO/inference/test100_images/"
cp $ROOT/preprocessed_mech2d_full/cad_coder/mech2d_clean_cadcoder.jsonl "$REPO/inference/$SPLIT.jsonl"
cd "$REPO"
source /workspace/envs/cad_coder/bin/activate
CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0} bash scripts/v1_5/eval/test_gencadcode.sh "$MODEL" "$SPLIT" > "$LOGDIR/official_vqa.log" 2>&1
python scripts/generate_model_cad.py --dataset_name "$SPLIT" --model_tested "$MODEL" --code_language cadquery --pc_reps 1 --parallel > "$LOGDIR/official_generate_model_cad.log" 2>&1
CKPT=${MODEL##*/}
rsync -a "inference/inference_results/$CKPT/$SPLIT/" "$ROOT/results/cad_coder_mech2d_full_official/raw_outputs/"
