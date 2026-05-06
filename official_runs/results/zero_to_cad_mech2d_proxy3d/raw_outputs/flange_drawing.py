import cadquery as cq
import math

module = 2.0
num_teeth = 20
pressure_angle_deg = 20.0
gear_thickness = 10.0
bore_diameter = 10.0
chamfer_size = 0.5

pitch_diameter = module * num_teeth
pitch_radius = pitch_diameter / 2.0
addendum = module
dedendum = 1.25 * module
outer_radius = pitch_radius + addendum
root_radius = pitch_radius - dedendum
base_radius = pitch_radius * math.cos(math.radians(pressure_angle_deg))

circular_pitch = math.pi * module
tooth_thickness = circular_pitch / 2.0
half_tooth_angle = (tooth_thickness / pitch_radius) / 2.0

def involute_points(r_base, r_outer, steps=15):
    t_max = math.sqrt((r_outer / r_base) ** 2 - 1.0)
    pts = []
    for i in range(steps + 1):
        t = t_max * i / steps
        x = r_base * (math.cos(t) + t * math.sin(t))
        y = r_base * (math.sin(t) - t * math.cos(t))
        pts.append((x, y))
    return pts

inv_pts = involute_points(base_radius, outer_radius, steps=15)
inv_pts_mirror = [(x, -y) for x, y in reversed(inv_pts)]

def rotate(pt, angle):
    x, y = pt
    ca = math.cos(angle)
    sa = math.sin(angle)
    return (x * ca - y * sa, x * sa + y * ca)

left_root = (root_radius * math.cos(-half_tooth_angle), root_radius * math.sin(-half_tooth_angle))
right_root = (root_radius * math.cos(half_tooth_angle), root_radius * math.sin(half_tooth_angle))
left_base = (base_radius * math.cos(-half_tooth_angle), base_radius * math.sin(-half_tooth_angle))
right_base = (base_radius * math.cos(half_tooth_angle), base_radius * math.sin(half_tooth_angle))

left_inv = [rotate(p, -half_tooth_angle) for p in inv_pts]
right_inv = [rotate(p, half_tooth_angle) for p in inv_pts_mirror]

profile_pts = []
profile_pts.append(left_root)
profile_pts.append(left_base)
profile_pts.extend(left_inv)
profile_pts.extend(right_inv)
profile_pts.append(right_root)

def _dedup(pts, tol=1e-6):
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) > tol or abs(p[1] - out[-1][1]) > tol:
            out.append(p)
    return out

profile_pts = _dedup(profile_pts)

gear_body = (
    cq.Workplane("XY")
    .polyline(profile_pts)
    .close()
    .extrude(gear_thickness)
)

gear_body = gear_body.faces(">Z").workplane().hole(bore_diameter)

try:
    gear_body = gear_body.edges().chamfer(chamfer_size)
except Exception:
    pass

result = gear_body