import cadquery as cq
from types import SimpleNamespace as Measures

m = Measures(
    outer_radius=30.0,
    height=20.0,
    boss_radius=12.0,
    boss_height=5.0,
    wall_thickness=2.0,
    dovetail_depth=4.0,
    dovetail_base=10.0,
    dovetail_tip=6.0,
    dovetail_height=8.0,
    chamfer=0.5,
)
inner_radius = m.boss_radius - m.wall_thickness

outer_disc = cq.Workplane("XY").circle(m.outer_radius).extrude(m.height)
hole = cq.Workplane("XY").circle(inner_radius).extrude(m.height)
base = outer_disc.cut(hole)

boss = cq.Workplane("XY").circle(m.boss_radius).extrude(m.boss_height).translate((0, 0, m.height))

result = base.union(boss)

wedge_profile = [
    (inner_radius, m.height - m.dovetail_height),
    (inner_radius + m.dovetail_base/2, m.height - m.dovetail_height),
    (inner_radius + m.dovetail_tip/2, m.height),
    (inner_radius, m.height)
]

wedge = (
    cq.Workplane("XZ")
    .polyline(wedge_profile)
    .close()
    .extrude(2 * m.outer_radius)
)

result = result.cut(wedge)

result = result.faces(">Z").edges().chamfer(m.chamfer)
