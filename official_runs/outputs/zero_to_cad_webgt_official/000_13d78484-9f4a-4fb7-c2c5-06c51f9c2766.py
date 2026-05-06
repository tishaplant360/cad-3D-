import cadquery as cq

arm_length = 80.0
arm_width = 20.0
arm_thickness = 10.0
rib_width = 15.0
rib_height = 5.0
rib_thickness = 4.0
hole_diameter = 4.0
counterbore_diameter = 7.0
counterbore_depth = 3.0
hole_spacing = 12.0
hole_count = 5
chamfer_size = 1.0

base = (
    cq.Workplane("XY")
    .rect(arm_length, arm_width)
    .extrude(arm_thickness)
)

rib = (
    base.faces(">Z")
    .workplane()
    .center(0, 0)
    .rect(rib_width, rib_thickness)
    .extrude(rib_height)
)

arm_with_rib = base.union(rib)

arm_chamfered = arm_with_rib.edges("|Z").chamfer(chamfer_size)

hole_positions = [
    (-(hole_count - 1) * hole_spacing / 2 + i * hole_spacing, 0)
    for i in range(hole_count)
]

result = (
    arm_chamfered
    .faces(">X")
    .workplane()
    .pushPoints(hole_positions)
    .cboreHole(hole_diameter, counterbore_diameter, counterbore_depth)
)
