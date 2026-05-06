import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,12))
r=w0.sketch().segment((-100,-72),(100,-72)).arc((85,0),(81,72)).segment((-100,72)).close().assemble().finalize().extrude(-24)