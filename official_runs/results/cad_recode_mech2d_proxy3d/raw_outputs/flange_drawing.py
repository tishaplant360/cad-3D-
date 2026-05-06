import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,6))
w1=cq.Workplane('XY',origin=(0,0,33))
r=w0.workplane(offset=-39/2).cylinder(39,17).union(w0.workplane(offset=-12/2).cylinder(12,50)).union(w1.workplane(offset=-37/2).cylinder(37,17))