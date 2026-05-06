import cadquery as cq
w0=cq.Workplane('YZ',origin=(-50,0,0))
r=w0.workplane(offset=15/2).moveTo(0,25).box(80,50,15).union(w0.sketch().segment((-40,-50),(-25,-50)).segment((-25,-18)).segment((-25,-17)).segment((-25,0)).segment((-40,0)).segment((-40,-32)).segment((-40,-33)).close().assemble().finalize().extrude(100))