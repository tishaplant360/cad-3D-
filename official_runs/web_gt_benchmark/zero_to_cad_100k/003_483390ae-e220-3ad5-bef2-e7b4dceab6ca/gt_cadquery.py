import cadquery as cq

flange_width = 80.0
flange_thickness = 10.0
groove_width = 4.0
groove_depth = 4.0
groove_fillet = 2.0
hole_diameter = 9.0
edge_clearance = 10.0
num_holes_x = 3
num_holes_y = 2
chamfer_distance = 1.0

base = cq.Workplane("XY").rect(flange_width, flange_width).extrude(flange_thickness)

outer_block = cq.Workplane("XY").rect(flange_width, flange_width).extrude(groove_depth)
inner_dim = flange_width - 2 * groove_width
inner_block = cq.Workplane("XY").rect(inner_dim, inner_dim).extrude(groove_depth)
rim = outer_block.cut(inner_block)
rim = rim.translate((0, 0, flange_thickness - groove_depth))
result = base.cut(rim)

result = result.edges("|Z").filter(lambda e: (
    e.Center().z > flange_thickness - groove_depth - 0.01 and e.Center().z < flange_thickness + 0.01
)).fillet(groove_fillet)

hole_pitch_x = (flange_width - 2 * edge_clearance) / (num_holes_x - 1)
hole_pitch_y = (flange_width - 2 * edge_clearance) / (num_holes_y - 1)
points = []
for i in range(num_holes_x):
    for j in range(num_holes_y):
        x = -flange_width / 2 + edge_clearance + i * hole_pitch_x
        y = -flange_width / 2 + edge_clearance + j * hole_pitch_y
        points.append((x, y))

result = result.faces(">Z").workplane().pushPoints(points).hole(hole_diameter)

result = result.edges("<<Z").chamfer(chamfer_distance)
