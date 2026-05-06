import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,15))
r=w0.sketch().segment((-50,-40),(50,-40)).segment((50,-20)).segment((10,-20)).segment((10,40)).segment((-10,40)).segment((-10,-20)).segment((-50,-20)).close().assemble().finalize().extrude(-30)