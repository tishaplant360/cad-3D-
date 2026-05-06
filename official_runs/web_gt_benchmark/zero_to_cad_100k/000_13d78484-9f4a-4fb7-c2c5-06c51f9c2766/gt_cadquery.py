import cadquery as cq
from types import SimpleNamespace as Measures

m = Measures(
    width=70.0,
    depth=20.0,
    height=10.0,
    flange_length=30.0,
    flange_thickness=5.0,
    rib_width=15.0,
    rib_thickness=4.0,
    rib_height=5.0,
    chamfer=1.0,
    hole=Measures(
        position_x=20.0,
        position_y=0.0,
        diameter=4.0,
        cbore_diameter=6.5,
        cbore_depth=3.0
    )
)

# base solid
base = cq.Workplane("XY").rect(m.width, m.depth).extrude(m.height)
# flange solid attached at +X side
flange = (
    cq.Workplane("XY")
    .rect(m.flange_length, m.flange_thickness)
    .translate(((m.width/2)+(m.flange_length/2), 0))
    .extrude(m.height)
)

result = base.union(flange)

# rib on top face, centered in depth
result = (
    result.faces(">Z").workplane()
    .rect(m.rib_width, m.rib_thickness)
    .extrude(m.rib_height)
)

# cbore hole through flange side (+X face)
result = (
    result.faces(">X").workplane(centerOption='CenterOfMass')
    .pushPoints([(m.flange_thickness/2, 0)])
    .cboreHole(m.hole.diameter, m.hole.cbore_diameter, m.hole.cbore_depth)
)

# chamfer outer vertical edges
result = result.edges("|Z").chamfer(m.chamfer)
