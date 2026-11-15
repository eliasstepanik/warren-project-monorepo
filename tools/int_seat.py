exec(open('/workspace/tools/int_helpers.py').read())
import math
from mathutils import Vector

DX = 0.36  # driver centreline (LHD, +X is driver's left when facing -Y)
wipe("Seat"); wipe("Harness")
M_SEAT = mat("Int_SeatShell", (0.05, 0.05, 0.055), 0.35)
M_PAD = mat("Int_SeatPad", (0.12, 0.12, 0.13), 0.9)
M_BELT = mat("Int_Harness", (0.75, 0.05, 0.03), 0.7)
M_METAL = mat("Int_Metal", (0.6, 0.6, 0.62), 0.3, 1.0)

# ---- spine (side profile, y,z) ----
ctrl = [(-0.24, 0.29), (0.02, 0.21), (0.17, 0.165), (0.25, 0.20), (0.31, 0.42),
        (0.37, 0.66), (0.42, 0.86), (0.46, 1.03)]
sp = smooth_path([(DX, y, z) for y, z in ctrl], rad=0.09, n=6)
sp = [Vector(p) for p in sp]
# resample by arc length
L = [0.0]
for i in range(1, len(sp)): L.append(L[-1] + (sp[i] - sp[i-1]).length)
TOT = L[-1]
def spine(s):
    d = s * TOT
    for i in range(1, len(L)):
        if L[i] >= d:
            t = (d - L[i-1]) / max(L[i] - L[i-1], 1e-6)
            p = sp[i-1].lerp(sp[i], t)
            tg = (sp[i] - sp[i-1]).normalized()
            n = Vector((0, -tg.z, tg.y)).normalized()
            return p, tg, n
    tg = (sp[-1] - sp[-2]).normalized()
    return sp[-1], tg, Vector((0, -tg.z, tg.y)).normalized()

keys = [(0.0, 0.215, 0.07), (0.25, 0.225, 0.11), (0.40, 0.235, 0.21), (0.52, 0.225, 0.19),
        (0.66, 0.225, 0.13), (0.76, 0.24, 0.11), (0.84, 0.17, 0.08), (0.91, 0.175, 0.22), (1.0, 0.17, 0.22)]
def prof(s):
    for i in range(1, len(keys)):
        if keys[i][0] >= s:
            a0, a1 = keys[i-1], keys[i]
            t = (s - a0[0]) / (a1[0] - a0[0]); t = t*t*(3-2*t)
            return a0[1] + (a1[1]-a0[1])*t, a0[2] + (a1[2]-a0[2])*t
    return keys[-1][1], keys[-1][2]

CURL = 1.12
def surf(s, u, off=0.0, scale_a=1.0):
    p, tg, n = spine(s)
    a, h = prof(s)
    th = u * CURL * math.pi / 2
    x = a * scale_a * math.sin(th)
    nn = h * (1 - math.cos(th)) / (1 - math.cos(CURL * math.pi / 2))
    return p + Vector((x, 0, 0)) + n * (nn + off)

def loft(name, NS, NU, fn, m, thick, sub=2):
    bm = bmesh.new()
    grid = [[bm.verts.new(fn(i/(NS-1), -1 + 2*j/(NU-1))) for j in range(NU)] for i in range(NS)]
    for i in range(NS-1):
        for j in range(NU-1):
            bm.faces.new((grid[i][j], grid[i][j+1], grid[i+1][j+1], grid[i+1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_from_bm(name, bm, "Interior", m, smooth=True)
    so = ob.modifiers.new("Thick", 'SOLIDIFY'); so.thickness = thick; so.offset = 0
    ss = ob.modifiers.new("Sub", 'SUBSURF'); ss.levels = sub; ss.render_levels = sub
    return ob

seat = loft("Seat_Shell", 40, 21, lambda s, u: surf(s, u), M_SEAT, 0.016)
# padded inserts (cushion + backrest + head)
def padfn(s0, s1, sa, off):
    return lambda s, u: surf(s0 + (s1-s0)*s, u*0.62, off, 1.0) if False else surf(s0 + (s1-s0)*s, u*0.55, off)
loft("Seat_Pad_Cushion", 12, 9, padfn(0.03, 0.40, 0.55, 0.018), M_PAD, 0.025)
loft("Seat_Pad_Back", 12, 9, padfn(0.50, 0.80, 0.55, 0.018), M_PAD, 0.025)
loft("Seat_Pad_Head", 6, 9, padfn(0.88, 0.99, 0.55, 0.016), M_PAD, 0.02)
# head-wing pads (inner faces)
for side in (-1, 1):
    loft(f"Seat_Pad_Wing_{'L' if side>0 else 'R'}", 6, 5,
         (lambda sd: (lambda s, u: surf(0.88 + 0.11*s, sd*(0.62 + 0.22*(u+1)/2), 0.012)))(side), M_PAD, 0.02)

# seat mounts: two side brackets + rails on floor
for side in (-1, 1):
    x = DX + side * 0.20
    box(f"Seat_Rail_{side}", (x, 0.12, 0.105), (0.03, 0.62, 0.03), M_METAL, bevel=0.004)
    # bracket plates following the shell side
    bm = bmesh.new()
    pts = [surf(s, side*0.95, -0.01) for s in (0.18, 0.32, 0.45, 0.58)]
    vs = [bm.verts.new(p) for p in pts] + [bm.verts.new((x, pts[-1].y, 0.12)), bm.verts.new((x, pts[0].y, 0.12))]
    bm.faces.new(vs)
    ob = mesh_from_bm(f"Seat_Bracket_{side}", bm, "Interior", M_METAL)
    so = ob.modifiers.new("Thick", 'SOLIDIFY'); so.thickness = 0.006

# ---- 6-point harness ----
W = 0.048
BUCK = surf(0.37, 0.0, 0.075)
def strap(name, pts, w=W):
    pts = smooth_path([tuple(p) for p in pts], rad=0.04, n=4)
    # strap face normal: perpendicular to tangent, roughly toward seat normal
    nrm = []
    P = [Vector(p) for p in pts]
    for i, p in enumerate(P):
        t = (P[min(i+1, len(P)-1)] - P[max(i-1, 0)]).normalized()
        # pick nearest spine normal by z
        s_guess = min(range(41), key=lambda k: (spine(k/40)[0] - Vector((DX, p.y, p.z))).length) / 40
        n = spine(s_guess)[2]
        n = (n - t * n.dot(t)).normalized()
        nrm.append(n)
    return strap_mesh(name, P, nrm, w)

def strap_mesh(name, P, nrm, w):
    bm = bmesh.new(); rows = []
    for i, p in enumerate(P):
        t = (P[min(i+1, len(P)-1)] - P[max(i-1, 0)]).normalized()
        sd = t.cross(nrm[i]).normalized() * w / 2
        rows.append((bm.verts.new(p - sd), bm.verts.new(p + sd)))
    for i in range(len(rows)-1):
        bm.faces.new((rows[i][0], rows[i][1], rows[i+1][1], rows[i+1][0]))
    ob = mesh_from_bm(name, bm, "Interior", M_BELT, smooth=True)
    so = ob.modifiers.new("Thick", 'SOLIDIFY'); so.thickness = 0.004; so.offset = 0
    return ob

HBAR = 0.62  # main hoop harness bar y
for side, tag in ((1, "L"), (-1, "R")):
    xo = side * 0.075
    sh = [Vector((DX + xo*1.2, HBAR - 0.03, 0.84)),
          surf(0.80, xo/0.24*0.9, 0.0) + Vector((0, 0.04, 0)),
          surf(0.78, xo/0.24*0.9, 0.025),
          surf(0.70, xo/0.24*0.8, 0.045),
          surf(0.58, xo/0.24*0.6, 0.065),
          surf(0.46, xo/0.24*0.4, 0.075),
          BUCK + Vector((xo*0.35, -0.0, 0.02))]
    strap(f"Harness_Shoulder_{tag}", sh)
    # lap belt: floor anchor outboard of seat -> over bolster -> buckle
    lap = [Vector((DX + side*0.31, 0.28, 0.12)),
           surf(0.43, side*1.0, 0.012) + Vector((side*0.03, 0, 0)),
           surf(0.42, side*0.75, 0.05),
           surf(0.39, side*0.35, 0.07),
           BUCK + Vector((side*0.045, 0, 0))]
    strap(f"Harness_Lap_{tag}", lap)
    # sub (crotch) straps
    sub = [Vector((DX + side*0.04, 0.02, 0.12)),
           surf(0.24, side*0.12, -0.02),
           surf(0.25, side*0.10, 0.02),
           surf(0.32, side*0.06, 0.05),
           BUCK + Vector((side*0.015, 0.0, -0.02))]
    strap(f"Harness_Sub_{tag}", sub, w=0.04)
    # adjuster buckles on shoulder straps
    p = surf(0.66, xo/0.24*0.75, 0.055)
    b = box(f"Harness_Adjust_{tag}", p, (0.06, 0.012, 0.03), M_METAL, bevel=0.003)
    b.rotation_euler = (math.radians(-70), 0, 0)
    # floor anchor eyes
    cyl(f"Harness_Anchor_{tag}", (DX + side*0.31, 0.28, 0.105), 0.022, 0.02, M_METAL)

_, _, nb = spine(0.37)
bk = cyl("Harness_Buckle", BUCK + nb*0.01, 0.042, 0.016, M_METAL, segs=32, bevel=0.003)
bk.rotation_euler = Vector((0, 0, 1)).rotation_difference(nb).to_euler()
bk2 = cyl("Harness_Buckle_Cam", BUCK + nb*0.02, 0.02, 0.012, M_PAD, segs=16)
bk2.rotation_euler = bk.rotation_euler
result = {"buckle": list(BUCK), "seat_top": list(surf(1.0, 0, 0)), "hip": list(spine(0.4)[0])}
