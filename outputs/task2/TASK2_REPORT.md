# Task 2: CAD/SVG Generation Model Evaluation Report

**Generated:** 2026-05-05 17:13:32
**GPU:** NVIDIA RTX A6000 (49GB)

## 1. Input Data Summary

| Data Type | Count |
|-----------|-------|
| Point clouds (.npz) | 11 |
| Engineering drawings (.png) | 6 |
| Scanned images (.png) | 12 |
| Text prompts (generated) | 11 |

## 2. CADRille (ICLR 2026)

- **Repository:** https://github.com/col14m/cadrille
- **Supported inputs:** Point clouds, images, text
- **Output format:** CadQuery Python → STEP/STL

### Results
| Metric | Value |
|--------|-------|
| Total runs | 22 |
| Successful | 22 |
| Failed | 0 |
| Setup errors | 0 |
| Avg inference time | 7.7s |
| Min/Max time | 2.4s / 20.3s |

### Inputs Used & Outputs
| Input | Mode | Output | Code Length |
|-------|------|--------|-------------|
| 000_cylinder_shaft | point_cloud | 000_cylinder_shaft_pc.py | 515 |
| 001_stepped_shaft | point_cloud | 001_stepped_shaft_pc.py | 426 |
| 002_rectangular_block | point_cloud | 002_rectangular_block_pc.py | 586 |
| 003_sphere_ball | point_cloud | 003_sphere_ball_pc.py | 618 |
| 004_cone_nozzle | point_cloud | 004_cone_nozzle_pc.py | 666 |
| 005_flange | point_cloud | 005_flange_pc.py | 437 |
| 006_l_bracket | point_cloud | 006_l_bracket_pc.py | 678 |
| 007_bracket_with_hole | point_cloud | 007_bracket_with_hole_pc.py | 791 |
| 008_t_bracket | point_cloud | 008_t_bracket_pc.py | 483 |
| 009_torus_ring | point_cloud | 009_torus_ring_pc.py | 710 |
| 010_hex_nut | point_cloud | 010_hex_nut_pc.py | 687 |
| flange_drawing | image | flange_drawing_img.py | 833 |
| hex_nut_drawing | image | hex_nut_drawing_img.py | 895 |
| l_bracket_drawing | image | l_bracket_drawing_img.py | 855 |
| spur_gear_drawing | image | spur_gear_drawing_img.py | 709 |
| stepped_shaft_drawing | image | stepped_shaft_drawing_img.py | 669 |
| t_bracket_orthographic | image | t_bracket_orthographic_img.py | 1436 |
| 000_cylinder_shaft | text | 000_cylinder_shaft_text.py | 241 |
| 001_stepped_shaft | text | 001_stepped_shaft_text.py | 330 |
| 002_rectangular_block | text | 002_rectangular_block_text.py | 183 |
| 003_sphere_ball | text | 003_sphere_ball_text.py | 265 |
| 004_cone_nozzle | text | 004_cone_nozzle_text.py | 283 |

## 2. OmniSVG (NeurIPS 2025)

- **Repository:** https://github.com/OmniSVG/OmniSVG
- **Supported inputs:** Text prompts, images
- **Output format:** SVG (vector graphics)

### Results
| Metric | Value |
|--------|-------|
| Total runs | 2 |
| Successful | 2 |
| Failed | 0 |
| Setup errors | 0 |
| Avg inference time | 348.9s |
| Min/Max time | 342.3s / 355.5s |

### Inputs Used & Outputs
| Input | Mode | Output | Code Length |
|-------|------|--------|-------------|
| text-to-svg | text-to-svg | text_to_svg | 22 |
| image-to-svg | image-to-svg | image_to_svg | 9 |

## 2. Zero-To-CAD (Autodesk, 2026)

- **Repository:** https://huggingface.co/ADSKAILab/Zero-To-CAD-Qwen3-VL-2B
- **Supported inputs:** 8 rendered views (256×256)
- **Output format:** CadQuery Python → STEP/STL

### Results
| Metric | Value |
|--------|-------|
| Total runs | 11 |
| Successful | 11 |
| Failed | 0 |
| Setup errors | 0 |
| Avg inference time | 56.4s |
| Min/Max time | 55.7s / 57.6s |

### Inputs Used & Outputs
| Input | Mode | Output | Code Length |
|-------|------|--------|-------------|
| flange_drawing | image_8view | flange_drawing.py | 6734 |
| hex_nut_drawing | image_8view | hex_nut_drawing.py | 5288 |
| l_bracket_drawing | image_8view | l_bracket_drawing.py | 6768 |
| spur_gear_drawing | image_8view | spur_gear_drawing.py | 3534 |
| stepped_shaft_drawing | image_8view | stepped_shaft_drawing.py | 6978 |
| t_bracket_orthographic | image_8view | t_bracket_orthographic.py | 6423 |
| 000_cylinder_shaft | pointcloud_rendered | 000_cylinder_shaft_from_pc.py | 3145 |
| 001_stepped_shaft | pointcloud_rendered | 001_stepped_shaft_from_pc.py | 6892 |
| 002_rectangular_block | pointcloud_rendered | 002_rectangular_block_from_pc.py | 4406 |
| 003_sphere_ball | pointcloud_rendered | 003_sphere_ball_from_pc.py | 8368 |
| 004_cone_nozzle | pointcloud_rendered | 004_cone_nozzle_from_pc.py | 2193 |

## 3. Observations & Quality Assessment

### CADRille
- State-of-the-art multi-modal CAD reconstruction (ICLR 2026)
- Accepts point clouds, images, AND text — most flexible
- Outputs executable CadQuery Python code
- Best suited for 3D mechanical part reconstruction

### OmniSVG
- Generates SVG vector graphics (2D), not 3D CAD
- Good for icon/illustration generation from text or images
- Different output domain than CAD — produces SVG paths, not solid models
- 4B model used to balance quality vs memory

### Zero-To-CAD
- Compact 2B parameter model (Qwen3-VL based)
- Designed for 8-view rendered input → CadQuery code
- Trained entirely on synthetic data
- May struggle with real engineering drawings (not its training distribution)
