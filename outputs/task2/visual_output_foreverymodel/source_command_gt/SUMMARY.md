# Source-command GT comparison

Folder: `/workspace/outputs/task2/visual_output_foreverymodel/source_command_gt`

GT is now built from `/workspace/previous/build_repo_inference_notebook.py` lines 153-275, the actual commands/functions that generated the synthetic point clouds.

## Source command vs stored input
- 000_cylinder_shaft: chamfer=0.00000000, max_abs_diff=0.0
- 001_stepped_shaft: chamfer=0.00000000, max_abs_diff=0.0
- 002_rectangular_block: chamfer=0.00000000, max_abs_diff=0.0
- 003_sphere_ball: chamfer=0.00000000, max_abs_diff=0.0
- 004_cone_nozzle: chamfer=0.00000000, max_abs_diff=0.0
- 005_flange: chamfer=0.00000000, max_abs_diff=0.0
- 006_l_bracket: chamfer=0.00000000, max_abs_diff=0.0
- 007_bracket_with_hole: chamfer=0.00000000, max_abs_diff=0.0
- 008_t_bracket: chamfer=0.00000000, max_abs_diff=0.0
- 009_torus_ring: chamfer=0.00000000, max_abs_diff=0.0
- 010_hex_nut: chamfer=0.00000000, max_abs_diff=0.0

## Model comparison summary
- valid CAD compared to source GT: 15
- false/failed CAD outputs: 18

## Best model matches
- cadrille/001_stepped_shaft_pc: chamfer=0.0919, shape=001_stepped_shaft
- cadrille/stepped_shaft_drawing_img: chamfer=0.1975, shape=001_stepped_shaft
- cadrille/000_cylinder_shaft_text: chamfer=0.2435, shape=000_cylinder_shaft
- cadrille/hex_nut_drawing_img: chamfer=0.2490, shape=010_hex_nut
- cadrille/005_flange_pc: chamfer=0.2829, shape=005_flange
- cadrille/001_stepped_shaft_text: chamfer=0.2850, shape=001_stepped_shaft
- cadrille/l_bracket_drawing_img: chamfer=0.2866, shape=006_l_bracket
- cadrille/009_torus_ring_pc: chamfer=0.3524, shape=009_torus_ring
- cadrille/004_cone_nozzle_text: chamfer=0.3534, shape=004_cone_nozzle
- cadrille/006_l_bracket_pc: chamfer=0.3573, shape=006_l_bracket

Note: `010_hex_nut` source command is not a real hex nut; the generator made a rectangular block plus cylindrical hole surface. This is why the previous label-based GT looked inaccurate.
