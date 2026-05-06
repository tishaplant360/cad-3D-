# Raster mechanical drawing preprocessing

Source images: `/workspace/official_runs/prepared/mech2d_drawings`
Output root: `/workspace/official_runs/preprocessed_raster_to_expected_inputs`

## Direct image-model preprocessing
Created cleaned 1024x1024 RGB images by: grayscale -> autocontrast -> binary threshold -> crop white margins -> square pad -> resize.

Use these for models that actually accept raster images:
- CAD-Coder: `/workspace/official_runs/preprocessed_raster_to_expected_inputs/cad_coder` plus `cadcoder_mech2d_manifest.jsonl`
- StarVector: `/workspace/official_runs/preprocessed_raster_to_expected_inputs/starvector`
- OmniSVG: `/workspace/official_runs/preprocessed_raster_to_expected_inputs/omnisvg`

## Models that need 3D proxy input
Zero-To-CAD, CAD-Recode, Cadrille, and Point2CAD cannot be made compatible by normal image preprocessing. They require a 3D object representation first. That means either:
1. use GT CAD/mesh and then render/sample the expected input, or
2. use a prior 2D-to-3D reconstruction step and clearly label results as proxy-pipeline results.

The status PNGs in each model folder explain the exact blocker/risk.
