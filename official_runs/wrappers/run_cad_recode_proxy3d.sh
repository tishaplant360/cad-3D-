#!/usr/bin/env bash
set -u
source /workspace/envs/cad_recode/bin/activate
python /workspace/official_runs/wrappers/run_cad_recode_proxy3d.py > /workspace/official_runs/results/cad_recode_mech2d_proxy3d.log 2>&1
