import cadquery as cq
w0=cq.Workplane('YZ',origin=(-100,0,0))
r=w0.sketch().segment((-1,-1),(1,-1)).segment((1,1)).segment((0,1)).arc((0,0),(-1,-1)).assemble().finalize().extrude(199).union(w0.sketch().arc((99,1),(98,0),(100,0)).arc((98,0),(99,1)).assemble().finalize().extrude(200))