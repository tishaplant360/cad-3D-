import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,-97))
w1=cq.Workplane('XY',origin=(0,-93))
r=w0.sketch().segment((-99,-100),(-99,-97)).segment((-96,-97)).segment((-96,-100)).segment((-98,-100)).close().assemble().finalize().extrude(16).union(w0.sketch().segment((92,-99),(99,-99)).segment((99,-95)).arc((96,-97),(92,-99)).assemble().finalize().extrude(194)).union(w1.sketch().segment((-99,-100),(-99,-97)).segment((-96,-97)).segment((-96,-100)).segment((-98,-100)).close().assemble().finalize().extrude(100))