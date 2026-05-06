import cadquery as cq
from types import SimpleNamespace as Measures

measures = Measures(
    length=80.0,
    width=12.0,
    thickness=2.0,
    notch=Measures(
        depth=4.0,
        width=20.0,
        radius=1.0
    ),
    hole=Measures(
        position=30.0,
        diameter=4.0,
        countersink_angle=90.0,
        countersink_depth=1.0
    ),
    rib=Measures(
        width=2.0,
        height=0.8,
        spacing=10.0,
        count=3
    ),
    edge_fillet=0.5,
    edge_chamfer=0.3
)

m = measures

result = (
    cq.Workplane("XY")
    .box(m.length, m.width, m.thickness)
    .translate((0, 0, 0.5 * m.thickness))
    .faces(">Y")
    .workplane()
    .center(-m.length/2 + m.notch.width/2, 0)
    .rect(m.notch.width, m.notch.depth)
    .cutBlind(-m.thickness)
    .faces(">Z")
    .workplane()
    .center(m.hole.position - m.length/2, 0)
    .cskHole(m.hole.diameter, m.hole.countersink_angle, m.hole.countersink_depth)
    .edges("|Z")
    .chamfer(m.edge_chamfer)
    .edges("|Z")
    .fillet(m.edge_fillet)
    .faces(">Z")
    .workplane()
    .rarray(m.rib.spacing, 0, m.rib.count, 1, center=True)
    .rect(m.rib.width, m.rib.height)
    .cutBlind(-m.rib.height)
)
