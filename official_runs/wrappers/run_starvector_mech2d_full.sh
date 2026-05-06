#!/usr/bin/env bash
set -u
source /workspace/cadenv/bin/activate
PYTHONPATH=/workspace/models/star-vector python /workspace/official_runs/wrappers/run_starvector_mech2d_full.py > /workspace/official_runs/results/starvector_mech2d_full.log 2>&1
