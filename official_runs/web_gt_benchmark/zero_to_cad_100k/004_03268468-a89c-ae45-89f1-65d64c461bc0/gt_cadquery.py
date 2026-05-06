import cadquery as cq

flange_length = 80.0
flange_width = 50.0
flange_thickness = 8.0
pocket_length = 30.0
pocket_width = 20.0
pocket_depth = 6.0
pocket_counterbore_dia = 10.0
pocket_counterbore_depth = 2.0
chamfer_size = 2.0
hole_dia = 12.0
hole_spacing = 60.0
rib_thickness = 3.0
rib_height = 40.0
rib_spacing = 15.0
edge_fillet = 0.5

# Base flange
result = (
    cq.Workplane("XY")
    .rect(flange_length, flange_width)
    .extrude(flange_thickness)
)
# Add ribs on top surface for stiffness
rib = (
    cq.Workplane("XY")
    .rect(rib_height, rib_thickness)
    .extrude(flange_thickness)
)
num_ribs = int((flange_length - rib_height) / rib_spacing) + 1
for i in range(num_ribs):
    offset = -flange_length/2 + rib_height/2 + i * rib_spacing
    result = result.union(rib.translate((offset, 0, 0)))
# Back‑drilled pocket (rectangular) on back face
result = (
    result
    .faces("<Z")
    .workplane()
    .center(0, 0)
    .rect(pocket_length, pocket_width)
    .cutBlind(pocket_depth)
)
# Counterbore at pocket entrance
result = (
    result
    .faces("<Z")
    .workplane()
    .center(0, 0)
    .hole(pocket_counterbore_dia, pocket_counterbore_depth)
)
# Chamfer on pocket opening edges (edges perpendicular to Z on back face)
result = result.faces("<Z").edges("#Z").chamfer(chamfer_size)
# M12 mounting holes on top surface, symmetric
result = (
    result
    .faces(">Z")
    .workplane()
    .center(-hole_spacing/2, 0)
    .hole(hole_dia)
    .center(hole_spacing, 0)
    .hole(hole_dia)
)
# Small edge fillet for safety on outer perimeter
result = result.edges("|Z").fillet(edge_fillet)
