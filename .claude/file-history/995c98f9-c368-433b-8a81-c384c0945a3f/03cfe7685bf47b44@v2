import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,0))
w1=cq.Workplane('XY',origin=(0,0,34))
r=w0.workplane(offset=-84/2).cylinder(84,8).union(w0.workplane(offset=-32/2).cylinder(32,14)).union(w1.workplane(offset=16/2).cylinder(16,20))
