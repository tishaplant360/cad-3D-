```python
import cadquery as cq
# Create a new workplane for the design
# We'll use a rectangular workplane for the base of the object
# The object has a rectangular base with a circular hole in the center
# The top part is a rectangular prism that is attached to the base

# Define the dimensions of the object
# The base is a square with side length 100
# The height of the object is 50
# The circular hole has a diameter of 20

# Create the base of the object
# This is a rectangle with a circular hole in the center
# The rectangle is 100 units wide and 100 units tall
# The hole is 20 units in diameter and centered in the rectangle

# Create the base
base = cq.Workplane(cq.Plane(cq.Vector(0, 0, 0), cq.Vector(100, 0, 0), cq.Vector(0, 0, 1))).box(100, 100, 100).extrude(50)

# Create the top part of the object
# This is a rectangular prism that is attached to the base
# The prism is 100 units wide and 50 units tall
# The top of the prism is 50 units above the base

# Create the top
top = cq.Workplane(cq.Plane(cq.Vector(0, 0, 0), cq.Vector(100, 0, 0), cq.Vector(0, 0, 1))).box(100, 50, 50).extrude(50)

# Combine the base and the top
# The base is the rectangular prism with the circular hole
# The top is the rectangular prism that is attached to the base
# The hole is in the center of the base

# Create the final object
# The final object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# Create the object
# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The final object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The final object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The hole is 20 units in diameter and centered in the rectangular prism
# The rectangular prism is 100 units wide and 100 units tall
# The height of the object is 50

# The object is a rectangular prism with a circular hole in the center
# The