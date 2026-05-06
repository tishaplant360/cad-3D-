import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,21))
r=w0.sketch().rect(100,86).circle(21,mode='s').finalize().extrude(-42)