import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,-92))
r=w0.workplane(offset=184/2).moveTo(0,-97).cylinder(184,3).union(w0.workplane(offset=185/2).moveTo(0,-97).cylinder(185,3))