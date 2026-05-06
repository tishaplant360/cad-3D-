# All Models Visual Comparison

Folder: `/workspace/outputs/all_models_visual_comparison`

This folder compares all available model artifacts found on the pod. It does not modify downloaded model inference code. Outputs are tagged as raw generated construction, official SVG/overlay output, postprocessed repair, or setup failure.

| Model | Items | Visualized | Category notes |
|---|---:|---:|---|
| cad_coder_repaired | 7 | 7 | postprocessed_repaired_not_raw |
| cad_coder_synthetic_fixed | 4 | 4 | synthetic_postprocessed_fixed_visual |
| cad_recode | 1 | 1 | setup_or_load_failed |
| cadreasoner | 2 | 2 | generated_code_executed |
| cadrille | 22 | 16 | generated_code_executed |
| classical_cv | 6 | 6 | classical_cv_overlay |
| hawp | 3 | 3 | setup_or_load_failed |
| omnisvg | 9 | 9 | official_svg_png |
| omnisvg_text | 22 | 22 | official_text_to_svg_png |
| zerotocad | 11 | 0 | generated_code_executed |

## What can be fixed without changing model inference code
- Use each repo official input format exactly: rendered views for vision-to-CAD, point-cloud tensors for point-cloud models, and clean raster drawings for SVG/vector models.
- Keep separate environments per model so transformer/CUDA dependency mismatches do not corrupt execution.
- Add deterministic output validation after inference: strip markdown fences, execute generated code in a sandbox, export STEP/STL, render, compute Chamfer/IoU, and mark false outputs.
- Use source-command GT for these synthetic point clouds. It matches `/workspace/inputs/*.npz` exactly.
- For Zero-To-CAD, rerun only through the official processor/model entrypoint and official expected input pack. The current generated code cannot be rendered because it does not construct CAD objects.

## What should not be counted as model accuracy
- Repaired CAD-Coder outputs are useful for downstream visualization, but they are postprocessed outputs, not untouched raw model inference.
- Label-based GT should not be used here; the source-command GT is the correct reference.
