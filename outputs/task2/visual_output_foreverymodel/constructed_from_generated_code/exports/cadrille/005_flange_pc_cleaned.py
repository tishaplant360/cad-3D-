import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,97))
w1=cq.Workplane('XY',origin=(0,0,90))
r=w0.sketch().segment((-99,-100),(-37,-100)).arc((-70,-84),(-99,-100)).assemble().finalize().extrude(-195).union(w1.sketch().segment((-99,-92),(-99,-89)).segment((-37,-89)).arc((-70,-73),(-99,-92)).assemble().reset().face(w1.sketch().segment((86,-92),(86,-89)).segment((99,-89)).arc((92,-84),(86,-92)).assemble()).finalize().extrude(-179))