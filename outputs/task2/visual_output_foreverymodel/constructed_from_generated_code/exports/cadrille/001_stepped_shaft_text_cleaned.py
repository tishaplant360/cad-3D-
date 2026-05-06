import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,52))
r=w0.workplane(offset=-104/2).moveTo(0,-1).cylinder(104,2).union(w0.sketch().segment((-100,-1),(-99,-1)).segment((-99,0)).close().assemble().reset().face(w0.sketch().segment((99,-1),(100,-1)).segment((100,1)).segment((99,0)).close().assemble()).finalize().extrude(-102))