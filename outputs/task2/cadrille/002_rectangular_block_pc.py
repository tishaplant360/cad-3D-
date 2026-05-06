import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,-97))
w1=cq.Workplane('XY',origin=(0,0,-93))
r=w0.sketch().segment((-100,-89),(-96,-89)).segment((-96,-87)).close().assemble().finalize().extrude(17).union(w0.sketch().segment((-96,-89),(-96,-87)).arc((-97,-88),(-96,-89)).assemble().finalize().extrude(193)).union(w1.sketch().segment((-96,-89),(-96,-87)).segment((-93,-87)).segment((-93,-90)).segment((-95,-90)).arc((-92,-92),(-88,-92)).segment((-88,-90)).segment((-86,-90)).segment((-86,-92)).arc((-83,-90),(-81,-87)).segment((-81,-89)).close().assemble().finalize().extrude(187))