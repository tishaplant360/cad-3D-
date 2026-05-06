import cadquery as cq
0)))
loop0=wp_sketch0.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop1=wp_sketch0.moveTo(0.4421052631578948, -0.3).lineTo(0.7578947368421053, -0.3).lineTo(1.0578947368421052, -0.3).lineTo(1.3105263157894738, -0.3).lineTo(1.3105263157894738, 0.3).lineTo(1.0578947368421052, 0.3).lineTo(0.7578947368421053, 0.3).lineTo(0.4421052631578948, 0.3).lineTo(0.18947368421052632, 0.3).lineTo(0.18947368421052632, -0.3).close()
solid0=wp_sketch0.add(loop0).add(loop1).extrude(0.09375)
solid=solid0
# Generating a workplane for sketch 1
wp_sketch1 = cq.Workplane(cq.Plane(cq.Vector(-0.75, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop2=wp_sketch1.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop3=wp_sketch1.moveTo(0.4421052631578948, -0.3).lineTo(0.7578947368421053, -0.3).lineTo(1.0578947368421052, -0.3).lineTo(1.3105263157894738, -0.3).lineTo(1.3105263157894738, 0.3).lineTo(1.0578947368421052, 0.3).lineTo(0.7578947368421053, 0.3).lineTo(0.4421052631578948, 0.3).lineTo(0.18947368421052632, 0.3).lineTo(0.18947368421052632, -0.3).close()
solid1=wp_sketch1.add(loop2).add(loop3).extrude(0.09375)
solid=solid.union(solid1)
# Generating a workplane for sketch 2
wp_sketch2 = cq.Workplane(cq.Plane(cq.Vector(-0.75, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop4=wp_sketch2.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop5=wp_sketch2.moveTo(0.4421052631578948, -0.3).lineTo(0.7578947368421053, -0.3).lineTo(1.0578947368421052, -0.3).lineTo(1.3105263157894738, -0.3).lineTo(1.3105263157894738, 0.3).lineTo(1.0578947368421052, 0.3).lineTo(0.7578947368421053, 0.3).lineTo(0.4421052631578948, 0.3).lineTo(0.18947368421052632, 0.3).lineTo(0.18947368421052632, -0.3).close()
solid2=wp_sketch2.add(loop4).add(loop5).extrude(0.09375)
solid=solid.union(solid2)
# Generating a workplane for sketch 3
wp_sketch3 = cq.Workplane(cq.Plane(cq.Vector(-0.75, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop6=wp_sketch3.moveTo(0.757894736842

# export hook added by test harness
_export_obj = None
for _name in ["solid", "result", "r", "model", "body", "part"]:
    if _name in globals():
        _export_obj = globals()[_name]
        break
if _export_obj is None:
    raise RuntimeError("no exportable CadQuery object variable found")
