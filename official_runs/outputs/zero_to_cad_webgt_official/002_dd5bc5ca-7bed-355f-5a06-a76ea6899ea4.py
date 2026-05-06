import cadquery as cq

# Parameters
bracket_length = 80.0
bracket_width = 30.0
bracket_thickness = 5.0
flange_height = 20.0
flange_thickness = 4.0
hole_diameter = 6.0
countersink_angle = 82.0
countersink_depth = 2.0
hole_spacing = 20.0
hole_offset_from_end = 15.0
chamfer_size = 1.0
fillet_radius = 1.5
rib_height = 3.0
rib_width = 6.0
rib_spacing = 15.0

# Base plate
base = (
    cq.Workplane("XY")
    .rect(bracket_length, bracket_width)
    .extrude(bracket_thickness)
)

# Flange on +Y side
flange = (
    base.faces(">Y")
    .workplane()
    .rect(bracket_length, flange_thickness)
    .extrude(flange_height)
)

# Combine base and flange
bracket = base.union(flange)

# Countersunk holes on flange top surface
hole_positions = [
    (hole_offset_from_end, flange_thickness / 2),
    (hole_offset_from_end + hole_spacing, flange_thickness / 2),
    (hole_offset_from_end + 2 * hole_spacing, flange_thickness / 2),
]
bracket = (
    bracket.faces(">Z")
    .workplane()
    .pushPoints(hole_positions)
    .cskHole(hole_diameter, countersink_angle, countersink_depth)
)

# Chamfer outer edges of flange (edges parallel to Z on +Y side)
bracket = (
    bracket.edges("|Z and >Y")
    .chamfer(chamfer_size)
)

# Fillet inner corner where base meets flange (edges parallel to Z on -X side)
bracket = (
    bracket.edges("|Z and <X")
    .fillet(fillet_radius)
)

# Add ribs on underside of base for stiffness
rib_count = int((bracket_length - 2 * hole_offset_from_end) // rib_spacing) + 1
rib_positions = [
    (hole_offset_from_end + i * rib_spacing, bracket_width / 2)
    for i in range(rib_count)
]
bracket = (
    bracket.faces("<Z")
    .workplane()
    .pushPoints(rib_positions)
    .rect(rib_width, rib_height)
    .extrude(-rib_height)
)

result = bracket