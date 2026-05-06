import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,17))
w1=cq.Workplane('YZ',origin=(80,0,0))
r=w0.workplane(offset=-18/2).moveTo(2,0).cylinder(18,15).union(w1.sketch().push([(0,-6)]).rect(46,22).push([(6,-6)]).circle(5,mode='s').finalize().extrude(-160))