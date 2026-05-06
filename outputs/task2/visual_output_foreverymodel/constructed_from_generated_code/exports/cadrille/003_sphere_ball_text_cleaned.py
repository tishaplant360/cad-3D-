import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,2))
r=w0.workplane(offset=-3/2).moveTo(-19,-97).cylinder(3,3).union(w0.sketch().push([(97,-1)]).circle(2).circle(1,mode='s').finalize().extrude(10)).union(w0.workplane(offset=3/2).moveTo(-19,-97).cylinder(3,3))