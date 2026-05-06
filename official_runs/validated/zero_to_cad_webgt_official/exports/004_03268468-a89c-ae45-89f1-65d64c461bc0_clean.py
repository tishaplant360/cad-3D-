import cadquery as cq

# Parameters
bracket_length = 80.0
bracket_width = 50.0
bracket_thickness = 8.0
rib_height = 4.0
rib_width = 6.0
rib_spacing = 12.0
hole_diameter = 10.0
hole_depth = 6.0
chamfer_distance = 2.0
mount_hole_diameter = 12.0
mount_hole_offset = 10.0

# Base plate
base = (
    cq.Workplane("XY")
    .rect(bracket_length, bracket_width)
    .extrude(bracket_thickness)
)

# Chamfer outer edges of the base plate
base = base.edges("<<Z").chamfer(chamfer_distance)

# Rib pattern on top face
rib_count = int((bracket_length - 2 * mount_hole_offset) // rib_spacing) + 1
rib_pattern = (
    base.faces(">Z").workplane()
    .rarray(rib_spacing, 0, rib_count, 1, center=True)
    .rect(rib_width, rib_height)
    .extrude(rib_height)
)

# Combine base and ribs
bracket = base.union(rib_pattern)

# Blind hole centered on top face
bracket = (
    bracket.faces("<Z").workplane()
    .hole(hole_diameter, depth=hole_depth)
)

# Mounting holes on each side (through)
mount_points = [
    (-bracket_length/2 + mount_hole_offset, 0),
    (bracket_length/2 - mount_hole_offset, 0)
]
bracket = (
    bracket.faces("<Z").workplane()
    .pushPoints(mount_points)
    .hole(mount_hole_diameter)
)

# Small fillet on vertical edges for safety
bracket = bracket.edges("|Z").fillet(0.5)

result = bracket