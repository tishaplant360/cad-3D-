import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,25))
r=w0.sketch().circle(100).circle(33,mode='s').push([(41.5,-61.5)]).rect(17,23,mode='s').finalize().extrude(-67).union(w0.workplane(offset=17/2).cylinder(17,39))