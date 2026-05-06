# Full mechanical raster preprocessing and proxy-3D inputs

Fair direct 2D image inputs are under `preprocessed_mech2d_full/{cad_coder,starvector,omnisvg}`.

Proxy 3D inputs are under `proxy3d_mech2d`. Five drawings use matched synthetic GT STL already present on the machine. `spur_gear_drawing` uses a rough generated gear proxy because no matched STL was found.

Use proxy results only as a pipeline test: raster drawing -> cleaned/routed input -> GT/proxy mesh -> model expected input -> model output. Do not report them as direct raster understanding by the 3D-only model.
