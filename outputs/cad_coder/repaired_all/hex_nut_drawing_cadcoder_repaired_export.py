import cadquery as cq
wp_sketch0 = cq.Workplane(cq.Plane(cq.Vector(-0.375, -0.375, 0.0), cq.Vector(1.0, 0.0, 0.0), cq.Vector(0.0, 0.0, 1.0)))
wp_loop0 = wp_sketch0
loop0=wp_loop0.moveTo(0.37894736842105264, 0.37894736842105264).circle(0.37894736842105264)
loop1=wp_loop0.moveTo(0.06315789473684211, 0.06315789473684211).circle(0.031578947368421054)
loop2=wp_loop0.moveTo(0.06315789473684211, 0.718421052631579).circle(0.031578947368421054)
loop3=wp_loop0.moveTo(0.718421052631579, 0.06315789473684211).circle(0.031578947368421054)
loop4=wp_loop0.moveTo(0.718421052631579, 0.718421052631579).circle(0.031578947368421054)
solid0=wp_loop0.add(loop0).add(loop1).add(loop2).add(loop3).add(loop4).extrude(0.03125)
solid=solid0
# Generating a workplane for sketch 0
wp_sketch0 = solid0
loop5=wp_sketch0.moveTo(0.37894736842105264, 0.37894736842105264).circle(0.37894736842105264)
loop6=wp_sketch0.moveTo(0.06315789473684211, 0.06315789473684211).circle(0.031578947368421054)
loop7=wp_sketch0.moveTo(0.06315789473684211, 0.718421052631579).circle(0.031578947368421054)
loop8=wp_sketch0.moveTo(0.718421052631579, 0.06315789473684211).circle(0.031578947368421054)
loop9=wp_sketch0.moveTo(0.718421052631579, 0.718421052631579).circle(0.031578947368421054)
solid0=wp_sketch0.add(loop5).add(loop6).add(loop7).add(loop8).add(loop9).extrude(0.03125)
solid=solid.union(solid0)
# Generating a workplane for sketch 1
wp_sketch1 = solid0


import cadquery as cq
try:
    cq.exporters.export(solid, r"/workspace/outputs/cad_coder/repaired_all/hex_nut_drawing_cadcoder_repaired.step")
    cq.exporters.export(solid, r"/workspace/outputs/cad_coder/repaired_all/hex_nut_drawing_cadcoder_repaired.stl")
except NameError:
    cq.exporters.export(solid0, r"/workspace/outputs/cad_coder/repaired_all/hex_nut_drawing_cadcoder_repaired.step")
    cq.exporters.export(solid0, r"/workspace/outputs/cad_coder/repaired_all/hex_nut_drawing_cadcoder_repaired.stl")
