import cadquery as cq
, 1.0)))
loop0=wp_sketch0.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop1=wp_sketch0.moveTo(0.7578947368421053, 0.0).circle(0.18947368421052632)
solid0=wp_sketch0.add(loop0).add(loop1).extrude(0.09375)
solid=solid0
# Generating a workplane for sketch 1
wp_sketch1 = cq.Workplane(cq.Plane(cq.Vector(-0.75, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop2=wp_sketch1.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop3=wp_sketch1.moveTo(0.7578947368421053, 0.0).circle(0.18947368421052632)
solid1=wp_sketch1.add(loop2).add(loop3).extrude(0.09375)
solid=solid.union(solid1)
# Generating a workplane for sketch 2
wp_sketch2 = cq.Workplane(cq.Plane(cq.Vector(-0.75, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop4=wp_sketch2.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop5=wp_sketch2.moveTo(0.7578947368421053, 0.0).circle(0.18947368421052632)
solid2=wp_sketch2.add(loop4).add(loop5).extrude(0.09375)
solid=solid.union(solid2)
# Generating a workplane for sketch 3
wp_sketch3 = cq.Workplane(cq.Plane(cq.Vector(-0.75, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop6=wp_sketch3.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop7=wp_sketch3.moveTo(0.7578947368421053, 0.0).circle(0.18947368421052632)
solid3=wp_sketch3.add(loop6).add(loop7).extrude(0.09375)
solid=solid.union(solid3)
# Generating a workplane for sketch 4
wp_sketch4 = cq.Workplane(cq.Plane(cq.Vector(-0.75, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop8=wp_sketch4.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop9=wp_sketch4.moveTo(0.7578947368421053, 0.0).circle(0.18947368421052632)
solid4=wp_sketch4.add(loop8).add(loop9).extrude(0.09375)
solid=solid.union(solid4)
# Generating a workplane for sketch 5
wp_sketch5 = cq.Workplane(cq.Plane(cq.Vector(-0.75, 0.0, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
loop10=wp_sketch5.moveTo(0.7578947368421053, 0.0).circle(0.7578947368421053)
loop11=wp_sketch5.moveTo(0.7578947368421053, 0.0).circle(0.18947368421052632)
solid5=wp_sketch5.add(loop10).add(loop11).extrude(0.09375)
solid=solid.union(solid5)
# Generating a workplane for sketch 6
wp_sketch6 = cq.Workplane(cq.Plane(cq.

# export hook added by test harness
_export_obj = None
for _name in ["solid", "result", "r", "model", "body", "part"]:
    if _name in globals():
        _export_obj = globals()[_name]
        break
if _export_obj is None:
    raise RuntimeError("no exportable CadQuery object variable found")
