import cadquery as cq
w0=cq.Workplane('XY',origin=(0,0,94))
w1=cq.Workplane('XY',origin=(0,0,91))
r=w0.sketch().segment((-99,-100),(-99,-99)).segment((-96,-99)).segment((-96,-100)).segment((-93,-100)).segment((-93,-96)).segment((-99,-96)).close().assemble().finalize().extrude(-189).union(w1.sketch().segment((-93,-100),(-93,-99)).segment((-39,-99)).arc((-67,-81),(-93,-61)).segment((-93,-41)).arc((-94,-50),(-93,-60)).segment((-93,-100)).close().assemble().finalize().extrude(-182))