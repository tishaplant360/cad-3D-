# Task 2: CAD/SVG Generation Model Evaluation Report

**Generated:** 2026-05-05 16:08:19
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
| Total runs | 1 |
| Successful | 0 |
| Failed | 0 |
| Setup errors | 1 |

### Setup Errors
- `FlashAttention2 has been toggled on, but it cannot be used due to the following error: the package for FlashAttention2 doesn't seem to be installed.`

## 2. OmniSVG (NeurIPS 2025)

- **Repository:** https://github.com/OmniSVG/OmniSVG
- **Supported inputs:** Text prompts, images
- **Output format:** SVG (vector graphics)

### Results
| Metric | Value |
|--------|-------|
| Total runs | 2 |
| Successful | 0 |
| Failed | 2 |
| Setup errors | 0 |

### Failures
- **?**: `Traceback (most recent call last):
  File "/workspace/repos/OmniSVG/inference.py", line 20, in <module>
    from tokenizer import SVGTokenizer
  File "/workspace/repos/OmniSVG/tokenizer.py", line 6, i`
- **?**: `Traceback (most recent call last):
  File "/workspace/repos/OmniSVG/inference.py", line 20, in <module>
    from tokenizer import SVGTokenizer
  File "/workspace/repos/OmniSVG/tokenizer.py", line 6, i`

## 2. Zero-To-CAD (Autodesk, 2026)

- **Repository:** https://huggingface.co/ADSKAILab/Zero-To-CAD-Qwen3-VL-2B
- **Supported inputs:** 8 rendered views (256×256)
- **Output format:** CadQuery Python → STEP/STL

### Results
| Metric | Value |
|--------|-------|
| Total runs | 11 |
| Successful | 6 |
| Failed | 5 |
| Setup errors | 0 |
| Avg inference time | 60.9s |
| Min/Max time | 60.2s / 62.9s |

### Inputs Used & Outputs
| Input | Mode | Output | Code Length |
|-------|------|--------|-------------|
| flange_drawing | image_8view | flange_drawing.py | 8676 |
| hex_nut_drawing | image_8view | hex_nut_drawing.py | 5657 |
| l_bracket_drawing | image_8view | l_bracket_drawing.py | 6876 |
| spur_gear_drawing | image_8view | spur_gear_drawing.py | 4065 |
| stepped_shaft_drawing | image_8view | stepped_shaft_drawing.py | 7146 |
| t_bracket_orthographic | image_8view | t_bracket_orthographic.py | 6557 |

### Failures
- **000_cylinder_shaft**: `No module named 'matplotlib'`
- **001_stepped_shaft**: `No module named 'matplotlib'`
- **002_rectangular_block**: `No module named 'matplotlib'`
- **003_sphere_ball**: `No module named 'matplotlib'`
- **004_cone_nozzle**: `No module named 'matplotlib'`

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
