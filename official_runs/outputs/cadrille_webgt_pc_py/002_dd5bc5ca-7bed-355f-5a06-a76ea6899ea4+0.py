import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,10))
r=w0.sketch().segment((-80,-54),(-79,-54)).segment((-79,-58)).segment((79,-58)).segment((79,-54)).segment((80,-54)).segment((64,54)).segment((79,54)).segment((79,58)).segment((-79,58)).segment((-79,54)).segment((-80,54)).close().assemble().finalize().extrude(-20)