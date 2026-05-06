import cadquery as cq
wp_sketch0 = cq.Workplane(cq.Plane(cq.Vector(-0.25263157894736843, -0.15197368421052632, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop0=wp_sketch0.moveTo(0.0, 0.0).threePointArc((0.013873889312216349, -0.03349453174041546), (0.04736842105263158, -0.04736842105263158)).lineTo(0.4578947368421053, -0.04736842105263158).threePointArc((0.49138926858252086, -0.03349453174041546), (0.5052631578947369, 0.0)).lineTo(0.5052631578947369, 0.30394736842105263).threePointArc((0.49138926858252086, 0.3374419001614681), (0.4578947368421053, 0.35131578947368425)).lineTo(0.04736842105263158, 0.35131578947368425).threePointArc((0.013873889312216349, 0.3374419001614681), (0.0, 0.30394736842105263)).lineTo(0.0, 0.0).close()
solid0=wp_sketch0.add(loop0).extrude(0.03125)
solid=solid0

import cadquery as cq
cq.exporters.export(solid, r"/workspace/outputs/cad_coder/repaired_all/stepped_shaft_drawing_cadcoder_repaired.step")
cq.exporters.export(solid, r"/workspace/outputs/cad_coder/repaired_all/stepped_shaft_drawing_cadcoder_repaired.stl")
