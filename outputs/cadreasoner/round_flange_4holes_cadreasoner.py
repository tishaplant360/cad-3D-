import cadquery as cq
w0=cq.Workplane('YZ',origin=(-10,0,0))
w1=cq.Workplane('YZ',origin=(10,0,0))
w2=cq.Workplane('YZ',origin=(11,0,0))
w3=cq.Workplane('YZ',origin=(10,0,0))
r=w1.sketch().push([(78,95)]).circle(5).reset().face(w1.sketch().segment((75,91),(82,91)).arc((83,92),(81,94)).segment((79,96)).close().assemble(),mode='s').finalize().extrude(10).union(w2.sketch().push([(78,95)]).circle(5).rect(7,7,mode='s').finalize().extrude(10)).union(w3.sketch().push([(78,95)]).circle(5).reset().face(w3.sketch().segment((74,91),(82,91)).segment((82,92)).segment((82,93)).segment((81,93)).segment((79,93)).close().assemble(),mode='s').finalize().extrude(81)).union(w1.sketch().push([(78,95)]).circle(5).rect(7,7,mode='s').finalize().extrude(10))