import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,93))
w1=cq.Workplane('XY',origin=(0,0,90))
r=w0.sketch().segment((-99,-99),(-92,-99)).segment((-92,-97)).segment((-90,-97)).segment((-90,-99)).segment((-53,-99)).segment((-53,-88)).segment((-99,-88)).close().assemble().finalize().extrude(-186).union(w1.sketch().segment((-99,-99),(-99,-88)).segment((-36,-88)).arc((-68,-68),(-99,-99)).assemble().finalize().extrude(-186))