import cadquery as cq

# Parameters
plate_length = 80.0
plate_width = 80.0
plate_thickness = 6.0
rib_height = 4.0
rib_offset = 4.0
hole_diameter = 9.0
hole_spacing_x = 30.0
hole_spacing_y = 30.0
hole_rows = 2
hole_cols = 3
edge_chamfer = 1.0
rib_fillet = 2.0

# Base plate
base = (
    cq.Workplane("XY")
    .rect(plate_length, plate_width)
    .extrude(plate_thickness)
)

# Peripheral rib (raised around perimeter)
rib = (
    base.faces(">Z").workplane()
    .rect(plate_length - 2 * rib_offset, plate_width - 2 * rib_offset)
    .extrude(rib_height)
)

# Combine base and rib
combined = base.union(rib)

# Fillet on rib vertical edges (edges parallel to Z)
combined = combined.edges("|Z").fillet(rib_fillet)

# Generate hole positions (grid centered)
points = []
start_x = -((hole_cols - 1) * hole_spacing_x) / 2
start_y = -((hole_rows - 1) * hole_spacing_y) / 2
for i in range(hole_cols):
    for j in range(hole_rows):
        points.append((start_x + i * hole_spacing_x, start_y + j * hole_spacing_y))

# Drill holes through the entire thickness (including rib)
combined = (
    combined.faces(">Z").workplane()
    .pushPoints(points)
    .hole(hole_diameter)
)

# Chamfer outer edges of the base plate (bottom face edges)
combined = combined.faces("<Z").edges().chamfer(edge_chamfer)

result = combined