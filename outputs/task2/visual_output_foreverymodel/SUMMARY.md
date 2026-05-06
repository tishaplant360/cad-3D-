# Task2 Synthetic GT Visual/Geometry Comparison

Output folder: `/workspace/outputs/task2/visual_output_foreverymodel`

## GT strategy
Procedural GT STEP/STL/PNG was generated from the synthetic primitive names. Point-cloud inputs are additionally rendered as input references. Drawing inputs are mapped to the closest synthetic primitive by filename.

## Summary
- GT shapes generated: 11/11
- CAD model comparisons: 33 total, 16 valid STEP/STL exports, 17 false/failed CAD outputs
- SVG visual comparisons: 31 total

## Best CAD geometric matches
- cadrille/001_stepped_shaft_pc: chamfer=0.0452, shape=001_stepped_shaft
- cadrille/hex_nut_drawing_img: chamfer=0.0850, shape=010_hex_nut
- cadrille/stepped_shaft_drawing_img: chamfer=0.0863, shape=001_stepped_shaft
- cadrille/spur_gear_drawing_img: chamfer=0.0998, shape=010_hex_nut
- cadrille/l_bracket_drawing_img: chamfer=0.1232, shape=006_l_bracket
- cadrille/000_cylinder_shaft_text: chamfer=0.1303, shape=000_cylinder_shaft
- cadrille/003_sphere_ball_pc: chamfer=0.1316, shape=003_sphere_ball
- cadrille/005_flange_pc: chamfer=0.1559, shape=005_flange

## Important caveat
This GT is reconstructed from the synthetic shape labels, not recovered from a hidden original generator. It is suitable for sanity checking visual/geometric similarity and filtering false outputs, but exact numeric accuracy depends on whether the procedural dimensions match the original synthetic generator.
