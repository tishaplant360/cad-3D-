import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,5))
r=w0.sketch().circle(43).circle(15,mode='s').push([(30,0),(0,30),(-30,0),(0,-30)]).circle(4,mode='s').finalize().extrude(-11)
