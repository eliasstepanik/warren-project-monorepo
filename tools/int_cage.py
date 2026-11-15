exec(open('/workspace/tools/int_helpers.py').read())
import math
from mathutils import Vector

DX = 0.36
for p in ("Cage", "Net", "DoorTrim", "Bulkhead", "Shelf"):
    wipe(p)
M_CAGE = mat("Int_Cage", (0.85, 0.85, 0.86), 0.35, 0.0)  # painted cage, placeholder light grey
M_CARB = mat("Int_Carbon", (0.03, 0.03, 0.035), 0.3)
M_NET = mat("Int_Net", (0.05, 0.05, 0.06), 0.9)
M_BELT = mat("Int_Harness", (0.75, 0.05, 0.03), 0.7)
M_ALC = mat("Int_Alcantara", (0.08, 0.08, 0.085), 0.95)

dg = bpy.context.evaluated_depsgraph_get()
body = bpy.data.objects['Body'].evaluated_get(dg)
def skin(o, d):
    o = Vector(o); d = Vector(d).normalized()
    ok, loc, n, i = body.ray_cast(o, d, depsgraph=dg)
    return loc if ok else None

R = 0.022    # 45 mm tube
INSET = 0.05
def hug(y, ang, cz=0.55, inset=INSET, side=1):
    d = Vector((side * math.cos(ang), 0, math.sin(ang)))
    h = skin((0, y, cz), d)
    return h - d * inset

def cage_tube(name, pts, rad=0.07, r=R):
    t = tube(name, smooth_path(pts, rad=rad, n=6), r, M_CAGE, res=5)
    return t

FLOOR = 0.115
# ---------- MAIN HOOP (behind seats) ----------
YH = 0.64
angs = [0, 25, 45, 62, 78, 90]
def hoop_pts(y, side, inset=INSET):
    half = [hug(y, math.radians(a), side=side, inset=inset) for a in angs]
    foot = Vector((half[0].x, y, FLOOR))
    return [foot] + half
L = hoop_pts(YH, 1); Rr = hoop_pts(YH, -1)
main = L + list(reversed(Rr))[1:]
main = [p for i, p in enumerate(main) if i == 0 or (p - main[i-1]).length > 1e-3]
cage_tube("Cage_MainHoop", [tuple(p) for p in main], rad=0.12)
# ---------- ROOF RAILS + A-PILLARS (fore/aft) ----------
ANG_R = math.radians(52)
rails = {}
for side in (1, -1):
    pts = []
    for y in (YH, 0.45, 0.25, 0.05, -0.08):
        pts.append(hug(y, ANG_R, side=side))
    top = pts[-1]
    # A-pillar down along windscreen edge to dash level, then to floor at front bulkhead
    ws_low = hug(-0.50, math.radians(18), cz=0.55, side=side)
    ws_low.z = max(ws_low.z, 0.80)
    foot = Vector((ws_low.x, -0.66, FLOOR + 0.05))
    pts += [ws_low, foot]
    cage_tube(f"Cage_RoofRail_{'L' if side>0 else 'R'}", [tuple(p) for p in pts], rad=0.1)
    rails[side] = pts
    # door bars: two-bar X (NASCAR style) at x close to door skin
    xd = side * 0.80
    hb = Vector((xd, YH - 0.02, 0.24))
    hm = Vector((xd, YH - 0.02, 0.62))
    af = Vector((xd, -0.60, 0.24))
    am = Vector((xd, -0.60, 0.66))
    cage_tube(f"Cage_DoorBar1_{side}", [tuple(hm), tuple(af)], rad=0.01)
    cage_tube(f"Cage_DoorBar2_{side}", [tuple(hb), tuple(am)], rad=0.01)
    # joiners connecting door bars into hoop leg and A-pillar foot
    cage_tube(f"Cage_DoorJoinRear_{side}", [tuple(hb), (main[0].x if side > 0 else main[-1].x, YH, 0.24)], rad=0.01)
    cage_tube(f"Cage_DoorJoinFront_{side}", [tuple(am), (foot.x, -0.62, 0.66)], rad=0.01)
    cage_tube(f"Cage_DoorJoinFrontLow_{side}", [tuple(af), (foot.x, -0.64, 0.24)], rad=0.01)
    # rear stays from hoop shoulder down/back to rear strut towers
    sh = hug(YH, math.radians(45), side=side)
    rear = Vector((side * 0.55, 1.30, 0.42))
    cage_tube(f"Cage_RearStay_{side}", [tuple(sh), tuple(rear)], rad=0.01, r=0.019)
    # front legs to strut tops (through dash)
    cage_tube(f"Cage_FrontLeg_{side}", [tuple(ws_low), (side * 0.50, -1.15, 0.62)], rad=0.01, r=0.019)
# front windscreen header bar across roof
cage_tube("Cage_Header", [tuple(rails[1][4]), tuple(hug(-0.08, math.radians(90))), tuple(rails[-1][4])], rad=0.15)
# dash bar between A-pillars (inside dash, slightly visible under its lip)
cage_tube("Cage_DashBar", [(rails[1][5].x, -0.48, 0.68), (rails[-1][5].x, -0.48, 0.68)])
# harness bar across main hoop at shoulder height, and hoop diagonal
hb_l = Vector((main[0].x - 0.0, YH, 0.84)); hb_r = Vector((main[-1].x, YH, 0.84))
# x at that height = interpolate hoop leg
def hoop_x_at(z, pts):
    for a, b in zip(pts, pts[1:]):
        if (a.z - z) * (b.z - z) <= 0:
            t = (z - a.z) / (b.z - a.z + 1e-9); return a.x + (b.x - a.x) * t
    return pts[-1].x
hb_l.x = hoop_x_at(0.84, L); hb_r.x = hoop_x_at(0.84, Rr)
cage_tube("Cage_HarnessBar", [tuple(hb_l), tuple(hb_r)])
cage_tube("Cage_HoopDiagonal", [(hoop_x_at(0.30, Rr), YH, 0.30), (hoop_x_at(1.0, L), YH, 1.0)])
# roof X
cage_tube("Cage_RoofX1", [tuple(rails[1][1]), tuple(rails[-1][3])], r=0.019)
cage_tube("Cage_RoofX2", [tuple(rails[-1][1]), tuple(rails[1][3])], r=0.019)
# gussets / weld collars at key nodes (small spheres hint at welds)
for nm, p in (("A", rails[1][4]), ("B", rails[-1][4]), ("C", hb_l), ("D", hb_r)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=R * 1.25)
    o = mesh_from_bm(f"Cage_Node_{nm}", bm, "Interior", M_CAGE, smooth=True); o.location = p
# hoop base plates
for side, p in ((1, main[0]), (-1, main[-1])):
    box(f"Cage_FootPlate_{side}", (p.x, YH, FLOOR - 0.003), (0.10, 0.10, 0.006), M_CAGE, bevel=0.002)

# ---------- REAR BULKHEAD + SHELF ----------
YB = YH + 0.08
sec = []
for a in range(-89, 91, 6):
    d = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
    h = skin((0, YB, 0.50), d)
    sec.append(h - d * 0.025)
right = [Vector((-p.x, p.y, p.z)) for p in reversed(sec)]
ZB = 0.80
outline = [p for p in right + sec]
outline = [Vector((p.x, YB, min(p.z, ZB))) for p in outline]
# clamp floor
outline = [Vector((p.x, YB, max(p.z, FLOOR))) for p in outline]
bm = bmesh.new()
# simple fan from centre
c = bm.verts.new((0, YB, 0.45))
vs = [bm.verts.new(p) for p in outline]
for i in range(len(vs) - 1):
    try: bm.faces.new((c, vs[i], vs[i+1]))
    except ValueError: pass
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
blk = mesh_from_bm("Bulkhead_Rear", bm, "Interior", M_CARB)
so = blk.modifiers.new("Thick", 'SOLIDIFY'); so.thickness = 0.012
# shelf: horizontal from bulkhead top back to rear glass foot
wmax = max(p.x for p in outline if p.z >= ZB - 0.01)
shelf = box("Shelf_Rear", (0, YB + 0.20, ZB), (2 * wmax, 0.40, 0.012), M_CARB, bevel=0.003)
# rib details on bulkhead
for x in (-0.45, 0.0, 0.45):
    box(f"Bulkhead_Rib_{x}", (x, YB - 0.012, 0.45), (0.04, 0.012, 0.6), M_CARB, bevel=0.004)

# ---------- DOOR TRIM (both sides) ----------
for side in (1, -1):
    tag = 'L' if side > 0 else 'R'
    bm = bmesh.new()
    ys = [-0.48 + i * 0.09 for i in range(11)]
    zs = [0.22 + j * 0.07 for j in range(9)]
    grid = []
    for y in ys:
        row = []
        for z in zs:
            h = skin((0, y, z), Vector((side, 0, 0)))
            row.append(bm.verts.new(h - Vector((side * 0.018, 0, 0))))
        grid.append(row)
    for i in range(len(ys) - 1):
        for j in range(len(zs) - 1):
            bm.faces.new((grid[i][j], grid[i+1][j], grid[i+1][j+1], grid[i][j+1]))
    dt = mesh_from_bm(f"DoorTrim_Card_{tag}", bm, "Interior", M_CARB, smooth=True)
    so = dt.modifiers.new("Thick", 'SOLIDIFY'); so.thickness = 0.008
    # pull strap + inner handle
    hx = skin((0, 0.05, 0.62), Vector((side, 0, 0))).x - side * 0.035
    strip(f"DoorTrim_PullStrap_{tag}", [(hx, -0.20, 0.66), (hx - side*0.02, -0.05, 0.60), (hx, 0.10, 0.66)],
          Vector((side, 0, 0)), 0.035, M_BELT, 0.004)
    box(f"DoorTrim_Armrest_{tag}", (hx + side * 0.005, -0.05, 0.50), (0.04, 0.45, 0.035), M_ALC, bevel=0.012)

# ---------- WINDOW NET (driver door, +X) ----------
def net_x(z):
    return 0.80 - (z - 0.95) * 0.75 - 0.045
Y0, Y1, Z0, Z1 = -0.30, 0.36, 0.86, 1.04
n_v, n_h = 9, 4
for i in range(n_v + 1):
    y = Y0 + (Y1 - Y0) * i / n_v
    tube(f"Net_V_{i}", [(net_x(Z0), y, Z0), (net_x(Z1), y, Z1)], 0.005, M_NET, res=1)
for j in range(n_h + 1):
    z = Z0 + (Z1 - Z0) * j / n_h
    tube(f"Net_H_{j}", [(net_x(z), Y0, z), (net_x(z), Y1, z)], 0.005, M_NET, res=1)
# net frame rod + latch
tube("Net_FrameRod", [(net_x(Z1), Y0 - 0.02, Z1 + 0.01), (net_x(Z1), Y1 + 0.02, Z1 + 0.01)], 0.008, M_CAGE)
tube("Net_Border", [(net_x(Z0), Y0, Z0), (net_x(Z0), Y1, Z0), (net_x(Z1), Y1, Z1), (net_x(Z1), Y0, Z1)], 0.009, M_BELT, cyclic=True, res=2)
result = {"hoop": [list(map(lambda v: round(v, 3), p)) for p in main], "rail_L": [list(map(lambda v: round(v, 3), p)) for p in rails[1]], "bulk_wmax": wmax}
