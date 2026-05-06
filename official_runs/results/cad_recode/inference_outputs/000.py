import cadquery as cq
w0=cq.Workplane('YZ',origin=(100,0,0))
w1=cq.Workplane('YZ',origin=(19,0,0))
r=w0.sketch().segment((-29,7),(-28,-22)).segment((29,-21)).segment((28,7)).close().assemble().push([(7,-9)]).circle(7,mode='s').finalize().extrude(-200).union(w1.sketch().segment((-6,8),(6,8)).segment((6,22)).arc((0,21),(-6,22)).close().assemble().finalize().extrude(-39))