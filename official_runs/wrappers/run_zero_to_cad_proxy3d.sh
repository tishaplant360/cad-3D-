#!/usr/bin/env bash
set -u
source /workspace/envs/zerotocad/bin/activate
python /workspace/official_runs/wrappers/run_zero_to_cad_proxy3d.py > /workspace/official_runs/results/zero_to_cad_mech2d_proxy3d.log 2>&1
