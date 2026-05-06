import cadquery as cq
import math

num_teeth = 16
module = 5.0
pitch_diameter = module * num_teeth
pitch_radius = pitch_diameter / 2.0
addendum = module
dedendum = 1.25 * module
outer_radius = pitch_radius + addendum
root_radius = pitch_radius - dedendum
gear_thickness = 10.0
helix_angle = 30.0
half_tooth_angle = math.pi / num_teeth

points = []
for i in range(num_teeth * 2):
    angle = i * half_tooth_angle
    radius = outer_radius if i % 2 == 0 else root_radius
    points.append((radius * math.cos(angle), radius * math.sin(angle)))

result = (
    cq.Workplane("XY")
    .polyline(points)
    .close()
    .twistExtrude(gear_thickness, helix_angle)
)
