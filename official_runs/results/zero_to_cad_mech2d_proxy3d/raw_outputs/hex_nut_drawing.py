import cadquery as cq
import math

num_teeth = 20
module = 2.0
pitch_diameter = module * num_teeth
pitch_radius = pitch_diameter / 2.0
addendum = module
dedendum = 1.25 * module
outer_radius = pitch_radius + addendum
root_radius = pitch_radius - dedendum
gear_thickness = 10.0
bore_diameter = 10.0
chamfer_size = 0.5

points = []
for i in range(num_teeth * 2):
    angle = i * math.pi / num_teeth
    radius = outer_radius if i % 2 == 0 else root_radius
    points.append((radius * math.cos(angle), radius * math.sin(angle)))

gear_body = (
    cq.Workplane("XY")
    .polyline(points)
    .close()
    .extrude(gear_thickness)
)

gear_with_bore = (
    gear_body
    .faces(">Z")
    .workplane()
    .hole(bore_diameter)
)

result = (
    gear_with_bore
    .edges("|Z")
    .chamfer(chamfer_size)
)
