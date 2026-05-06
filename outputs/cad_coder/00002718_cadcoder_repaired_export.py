import cadquery as cq
wp_sketch0 = cq.Workplane(cq.Plane(cq.Vector(0.0, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop0=wp_sketch0.moveTo(0.04736842105263158, 0.0).lineTo(0.04736842105263158, 0.1736842105263158).lineTo(0.49736842105263157, 0.1736842105263158).lineTo(0.49736842105263157, 0.0).lineTo(0.5447368421052632, 0.0).lineTo(0.5447368421052632, 0.3473684210526316).lineTo(0.49736842105263157, 0.3473684210526316).lineTo(0.49736842105263157, 0.49736842105263157).lineTo(0.04736842105263158, 0.49736842105263157).lineTo(0.04736842105263158, 0.3473684210526316).lineTo(0.0, 0.3473684210526316).lineTo(0.0, 0.0).close()
solid0=wp_sketch0.add(loop0).extrude(0.75)
solid=solid0

cq.exporters.export(solid, "/workspace/outputs/cad_coder/00002718_cadcoder_repaired.step")
cq.exporters.export(solid, "/workspace/outputs/cad_coder/00002718_cadcoder_repaired.stl")
