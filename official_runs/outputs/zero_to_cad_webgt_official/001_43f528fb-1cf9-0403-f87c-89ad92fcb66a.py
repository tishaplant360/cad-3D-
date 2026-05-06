import cadquery as cq

outer_radius = 30.0
inner_radius = 10.0
knob_height = 20.0
boss_radius = 12.0
boss_height = 5.0
slot_width = 3.0
slot_depth = 8.0
slot_count = 6
chamfer_size = 0.5

# Base knob body
base = (
    cq.Workplane('XY')
    .circle(outer_radius)
    .extrude(knob_height)
    .faces('>Z')
    .workplane()
    .tag('knob_top')
)

# Central boss
boss = (
    base
    .workplaneFromTagged('knob_top')
    .circle(boss_radius)
    .extrude(boss_height)
)

# Through hole for shaft
hole = (
    boss
    .faces('>Z')
    .workplane()
    .circle(inner_radius)
    .cutBlind(- (knob_height + boss_height))
)

# Radial slots for grip
slots = (
    hole
    .workplaneFromTagged('knob_top')
    .transformed(offset=(0, 0, knob_height/2))
    .polarArray(0, 0, 360, slot_count)
    .center(inner_radius + slot_depth/2, 0)
    .rect(slot_width, slot_depth)
    .cutBlind(- (knob_height + boss_height))
)

# Chamfer top edge of boss
result = (
    slots
    .edges('>Z')
    .chamfer(chamfer_size)
)
