# Visual output folder for every model

Root: /workspace/official_runs/results/visual_output_foreverymodel

Use the PNGs in `raster_mechanical_images` first for the mechanical drawing raster task.

## Raster mechanical image comparisons
- Img2CAD: 6 panels. Folder: /workspace/official_runs/results/visual_output_foreverymodel/raster_mechanical_images/Img2CAD. Expected input: 2D raster engineering drawing. Output: DXF/I2C, rendered as PNG panel. Note: Directly compatible with mechanical drawing raster images.
- LCNN: 24 panels. Folder: /workspace/official_runs/results/visual_output_foreverymodel/raster_mechanical_images/LCNN. Expected input: raster line drawing/image. Output: SVG wireframe variants. Note: Direct 2D raster-compatible; creates wireframe lines, not semantic CAD features.
- OmniSVG: 5 panels. Folder: /workspace/official_runs/results/visual_output_foreverymodel/raster_mechanical_images/OmniSVG_partial. Expected input: raster image/graphic. Output: SVG candidates rendered to PNG. Note: Partial because process was stopped mid-run.

## Expected-format comparisons, not direct mechanical raster comparisons
- CAD-Coder: 5 panels. Folder: /workspace/official_runs/results/visual_output_foreverymodel/expected_format_runs/CAD-Coder. Expected input: single raster object render/photo. Output: CadQuery/Python -> STEP/STL. Note: CAD-Coder accepts raster images, but expected images are object renders/photos, not dimensioned 2D engineering sheets.
- CAD-Recode: 5 panels. Folder: /workspace/official_runs/results/visual_output_foreverymodel/expected_format_runs/CAD-Recode. Expected input: 3D point cloud. Output: CadQuery/Python -> STEP/STL. Note: Not direct raster-to-CAD. A raster image would first need a 3D reconstruction/view-to-point-cloud step.
- Cadrille: 4 panels. Folder: /workspace/official_runs/results/visual_output_foreverymodel/expected_format_runs/Cadrille. Expected input: 3D point cloud / shape representation. Output: CadQuery/Python -> STEP/STL. Note: Not direct raster-to-CAD. It is evaluated on its expected 3D-format input.
- Zero-To-CAD: 5 panels. Folder: /workspace/official_runs/results/visual_output_foreverymodel/expected_format_runs/Zero-To-CAD. Expected input: multi-view rendered images of one 3D object. Output: CadQuery/Python -> STEP/STL. Note: Raster input is allowed only as multiple clean rendered object views, not a mechanical drawing sheet.
- LCNN_on_CADCoder_images: 30 panels. Folder: /workspace/official_runs/results/visual_output_foreverymodel/expected_format_runs/LCNN_on_CADCoder_images. Expected input: raster image. Output: SVG wireframes. Note: Older run on CADCoder raster images; useful but less representative than mech2d drawings.
- OmniSVG_on_CADCoder_images: 9 panels. Folder: /workspace/official_runs/results/visual_output_foreverymodel/expected_format_runs/OmniSVG_on_CADCoder_images. Expected input: raster image. Output: SVG rendered candidates. Note: Older run on CADCoder raster images; useful but less representative than mech2d drawings.

## Failed / no valid visual yet
- CADReasoner, Point2CAD, StarVector have status cards under `failed_or_no_valid_visual`.
