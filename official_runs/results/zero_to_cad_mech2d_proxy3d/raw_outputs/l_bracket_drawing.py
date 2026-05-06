import cadquery as cq
result = cq.Workplane('XY').rect(10,5).transformed(rotate=(0,45,0)).rect(20,10).loft()
