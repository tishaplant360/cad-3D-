import cadquery as cq
w0=cq.Workplane('ZX',origin=(0,-100,0))
r=w0.sketch().segment((-100,-97),(-43,-97)).segment((-43,-43)).segment((-100,-43)).segment((-100,-55)).segment((-98,-55)).segment((-98,-57)).segment((-100,-57)).close().assemble().finalize().extrude(103).union(w0.workplane(offset=80/2).moveTo(-49.5,-42.5).box(99,1,80)).union(w0.workplane(offset=200/2).moveTo(-49,-43).cylinder(200,1))