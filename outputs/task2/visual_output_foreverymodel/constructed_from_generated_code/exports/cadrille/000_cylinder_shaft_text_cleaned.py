import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,-2))
r=w0.workplane(offset=-28/2).moveTo(0,-98).cylinder(28,2).union(w0.workplane(offset=32/2).moveTo(0,-98).cylinder(32,2)).union(w0.workplane(offset=33/2).moveTo(0,-98).cylinder(33,2))