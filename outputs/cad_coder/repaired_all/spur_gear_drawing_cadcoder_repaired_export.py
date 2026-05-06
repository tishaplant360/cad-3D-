import cadquery as cq
wp_sketch0 = cq.Workplane(cq.Plane(cq.Vector(-0.75, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop0=wp_sketch0.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop1=wp_sketch0.moveTo(0.7578947368421053, 0.0).circle(0.6789473684210526)
solid0=wp_sketch0.add(loop0).add(loop1).extrude(0.1015625)
solid=solid0
wp_sketch0 = cq.Workplane(cq.Plane(cq.Vector(-0.75, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop0=wp_sketch0.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop1=wp_sketch0.moveTo(0.7578947368421053, 0.0).circle(0.6789473684210526)
solid0=wp_sketch0.add(loop0).add(loop1).extrude(-0.1015625)
solid=solid.union(solid0)
# Generating a workplane for sketch 1
wp_sketch1 = cq.Workplane(cq.Plane(cq.Vector(-0.671875, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop2=wp_sketch1.moveTo(0.6789473684210526, 0.0).circle(0.6789473684210526)
loop3=wp_sketch1.moveTo(0.6789473684210526, 0.0).circle(0.5664473684210527)
solid1=wp_sketch1.add(loop2).add(loop3).extrude(0.1015625)
solid_temp=solid1
wp_sketch1 = cq.Workplane(cq.Plane(cq.Vector(-0.671875, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop2=wp_sketch1.moveTo(0.6789473684210526, 0.0).circle(0.6789473684210526)
loop3=wp_sketch1.moveTo(0.6789473684210526, 0.0).circle(0.5664473684210527)
solid1=wp_sketch1.add(loop2).add(loop3).extrude(-0.1015625)
solid_temp=solid_temp.union(solid1)
# Generating a workplane for sketch 2


import cadquery as cq
try:
    cq.exporters.export(solid, r"/workspace/outputs/cad_coder/repaired_all/spur_gear_drawing_cadcoder_repaired.step")
    cq.exporters.export(solid, r"/workspace/outputs/cad_coder/repaired_all/spur_gear_drawing_cadcoder_repaired.stl")
except NameError:
    cq.exporters.export(solid0, r"/workspace/outputs/cad_coder/repaired_all/spur_gear_drawing_cadcoder_repaired.step")
    cq.exporters.export(solid0, r"/workspace/outputs/cad_coder/repaired_all/spur_gear_drawing_cadcoder_repaired.stl")
