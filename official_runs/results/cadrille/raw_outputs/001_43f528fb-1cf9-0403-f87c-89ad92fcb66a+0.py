import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,20))
r=w0.sketch().circle(80).circle(27,mode='s').push([(32,-48)]).rect(10,34,mode='s').finalize().extrude(-53).union(w0.workplane(offset=13/2).cylinder(13,31))