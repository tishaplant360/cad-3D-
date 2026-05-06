import cadquery as cq
wp_sketch0 = cq.Workplane(cq.Plane(cq.Vector(-0.375, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
wp_loop0 = wp_sketch0.moveTo(0.75, 0.0).threePointArc((0.375, 0.375), (0.0, 0.0)).close()
loop0=wp_loop0.moveTo(0.18947368421052632, 0.04736842105263158).circle(0.04736842105263158)
loop1=wp_loop0.moveTo(0.18947368421052632, -0.04736842105263158).circle(0.04736842105263158)
loop2=wp_loop0.moveTo(0.37894736842105264, 0.0).circle(0.04736842105263158)
loop3=wp_loop0.moveTo(0.5605263157894737, 0.04736842105263158).circle(0.04736842105263158)
loop4=wp_loop0.moveTo(0.5605263157894737, -0.04736842105263158).circle(0.04736842105263158)
solid0=wp_loop0.add(loop0).add(loop1).add(loop2).add(loop3).add(loop4).extrude(0.0078125)
solid=solid0
wp_loop0=wp_sketch0.moveTo(0.75, 0.0).threePointArc((0.375, 0.375), (0.0, 0.0)).close()
loop0=wp_loop0.moveTo(0.18947368421052632, 0.04736842105263158).circle(0.04736842105263158)
loop1=wp_loop0.moveTo(0.18947368421052632, -0.04736842105263158).circle(0.04736842105263158)
loop2=wp_loop0.moveTo(0.37894736842105264, 0.0).circle(0.04736842105263158)
loop3=wp_loop0.moveTo(0.5605263157894737, 0.04736842105263158).circle(0.04736842105263158)
loop4=wp_loop0.moveTo(0.5605263157894737, -0.04736842105263158).circle(0.04736842105263158)
solid0=wp_loop0.add(loop0).add(loop1).add(loop2).add(loop3).add(loop4).extrude(-0.0078125)
solid=solid.union(solid0)


import cadquery as cq
try:
    cq.exporters.export(solid, r"/workspace/outputs/cad_coder/repaired_all/flange_drawing_cadcoder_repaired.step")
    cq.exporters.export(solid, r"/workspace/outputs/cad_coder/repaired_all/flange_drawing_cadcoder_repaired.stl")
except NameError:
    cq.exporters.export(solid0, r"/workspace/outputs/cad_coder/repaired_all/flange_drawing_cadcoder_repaired.step")
    cq.exporters.export(solid0, r"/workspace/outputs/cad_coder/repaired_all/flange_drawing_cadcoder_repaired.stl")
