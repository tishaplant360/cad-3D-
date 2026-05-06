import cadquery as cq
wp_sketch0 = cq.Workplane(cq.Plane(cq.Vector(-0.5390625, 0.0, -0.75), cq.Vector(1.0, 6.123233995736766e-17, -6.123233995736766e-17), cq.Vector(6.123233995736766e-17, -1.0, 6.123233995736766e-17)))
loop0=wp_sketch0.moveTo(1.0736842105263158, 0.0).lineTo(1.0736842105263158, 1.5).lineTo(0.0, 1.5).lineTo(0.0, 0.0).close()
loop1=wp_sketch0.moveTo(0.5447368421052632, 0.04736842105263158).lineTo(0.5447368421052632, 1.4526315789473685).lineTo(0.04736842105263158, 1.4526315789473685).lineTo(0.04736842105263158, 0.04736842105263158).close()
solid0=wp_sketch0.add(loop0).add(loop1).extrude(0.0078125)
solid=solid0
wp_sketch0 = cq.Workplane(cq.Plane(cq.Vector(-0.5390625, 0.0, -0.75), cq.Vector(1.0, 6.123233995736766e-17, -6.123233995736766e-17), cq.Vector(6.123233995736766e-17, -1.0, 6.123233995736766e-17)))
loop0=wp_sketch0.moveTo(1.0736842105263158, 0.0).lineTo(1.0736842105263158, 1.5).lineTo(0.0, 1.5).lineTo(0.0, 0.0).close()
loop1=wp_sketch0.moveTo(0.5447368421052632, 0.04736842105263158).lineTo(0.5447368421052632, 1.4526315789473685).lineTo(0.04736842105263158, 1.4526315789473685).lineTo(0.04736842105263158, 0.04736842105263158).close()
solid0=wp_sketch0.add(loop0).add(loop1).extrude(-0.0078125)
solid=solid.union(solid0)


import cadquery as cq
try:
    cq.exporters.export(solid, r"/workspace/outputs/cad_coder/repaired_all/t_bracket_orthographic_cadcoder_repaired.step")
    cq.exporters.export(solid, r"/workspace/outputs/cad_coder/repaired_all/t_bracket_orthographic_cadcoder_repaired.stl")
except NameError:
    cq.exporters.export(solid0, r"/workspace/outputs/cad_coder/repaired_all/t_bracket_orthographic_cadcoder_repaired.step")
    cq.exporters.export(solid0, r"/workspace/outputs/cad_coder/repaired_all/t_bracket_orthographic_cadcoder_repaired.stl")
