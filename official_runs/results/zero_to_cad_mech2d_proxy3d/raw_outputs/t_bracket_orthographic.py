import cadquery as cq
import math

# Parameters
outer_radius = 40.0
inner_radius = 30.0
wall_thickness = outer_radius - inner_radius
height = 60.0
rib_thickness = 2.0
rib_height = 10.0
rib_count = 6
vent_slot_width = 5.0
vent_slot_height = 12.0
vent_slot_count = 8
chamfer_size = 1.0

# Base shell profile (XZ plane) and revolve
profile = (
    cq.Workplane("XZ")
    .moveTo(inner_radius, 0)
    .lineTo(inner_radius, height)
    .lineTo(outer_radius, height)
    .lineTo(outer_radius, 0)
    .close()
)
base_shell = profile.revolve()

# Internal ribs (radial plates) added by union
rib = (
    cq.Workplane("XY")
    .center(inner_radius + wall_thickness/2, 0)
    .rect(rib_thickness, rib_height)
    .extrude(wall_thickness)
)
rib_union = rib
for i in range(1, rib_count):
    angle = i * 360.0 / rib_count
    rib_union = rib_union.union(rib.rotate((0, 0, 0), (0, 0, 1), angle))
base_with_ribs = base_shell.union(rib_union)

# Vent slots (radial cuts) created by union of rectangular prisms
slot = (
    cq.Workplane("XY")
    .center(outer_radius - wall_thickness/2, 0)
    .rect(vent_slot_width, vent_slot_height)
    .extrude(wall_thickness)
)
slot_union = slot
for i in range(1, vent_slot_count):
    angle = i * 360.0 / vent_slot_count
    slot_union = slot_union.union(slot.rotate((0, 0, 0), (0, 0, 1), angle))
base_with_vents = base_with_ribs.cut(slot_union)

# Chamfer outer edges
result = base_with_vents.edges("|Z").chamfer(chamfer_size)
