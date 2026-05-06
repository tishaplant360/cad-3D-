import cadquery as cq
import math

# Parameters
gear_outer_radius = 40.0
gear_inner_radius = 20.0
gear_thickness = 10.0
num_teeth = 20
tooth_height = 5.0
tooth_width = (2 * math.pi * gear_outer_radius) / num_teeth * 0.6
helix_angle_deg = 15.0
helix_angle_rad = math.radians(helix_angle_deg)
# Twist angle for twistExtrude (degrees)
# twist = (gear_thickness * tan(helix_angle) * 360) / (2 * pi * radius)
# radius chosen to give desired twist over the thickness
twist_angle = (gear_thickness * math.tan(helix_angle_rad) * 360) / (2 * math.pi * gear_outer_radius)

# Base cylinder (gear body without teeth)
base = (
    cq.Workplane("XY")
    .circle(gear_outer_radius)
    .extrude(gear_thickness)
)

# Single tooth profile positioned at outer radius
single_tooth = (
    cq.Workplane("XY")
    .center(gear_outer_radius, 0)
    .rect(tooth_width, tooth_height)
)

# Array of teeth around the gear
teeth = (
    single_tooth
    .polarArray(0, 0, 360, num_teeth)
)

# Helical extrusion of teeth
teeth_helical = (
    teeth
    .twistExtrude(gear_thickness, twist_angle)
)

# Combine base and teeth
gear = base.union(teeth_helical)

# Central bore
gear = gear.faces("<Z").workplane().hole(gear_inner_radius * 2)

# Keyway slot on one side
keyway_width = 4.0
keyway_depth = 2.0
gear = (
    gear.faces("<Z").workplane()
    .center(gear_outer_radius - keyway_depth/2, 0)
    .rect(keyway_width, keyway_depth)
    .cutBlind(-gear_thickness)
)

result = gear