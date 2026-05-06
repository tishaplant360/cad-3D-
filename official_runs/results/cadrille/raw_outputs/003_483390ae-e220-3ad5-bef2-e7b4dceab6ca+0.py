import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,2))
r=w0.sketch().rect(160,160).reset().face(w0.sketch().segment((-64,-68),(64,-68)).segment((64,-48)).arc((69,-36),(64,-24)).segment((64,68)).segment((-64,68)).close().assemble(),mode='s').finalize().extrude(-12).union(w0.sketch().rect(144,144).push([(10,-61)]).circle(10,mode='s').finalize().extrude(8))