exec(open('/workspace/tools/int_helpers.py').read())
import math
from mathutils import Vector, Matrix, Euler

DX = 0.36
for p in ("Wheel", "Column", "Dash", "Console", "Pedal", "Footwell"):
    wipe(p)
M_CARB = mat("Int_Carbon", (0.03, 0.03, 0.035), 0.3)
M_ALC = mat("Int_Alcantara", (0.08, 0.08, 0.085), 0.95)
M_METAL = mat("Int_Metal", (0.6, 0.6, 0.62), 0.3, 1.0)
M_ALU = mat("Int_Alu", (0.75, 0.75, 0.78), 0.4, 1.0)
M_BTN_R = mat("Int_Btn_Red", (0.8, 0.05, 0.03), 0.4)
M_BTN_Y = mat("Int_Btn_Yel", (0.9, 0.65, 0.05), 0.4)
M_BTN_B = mat("Int_Btn_Blu", (0.05, 0.25, 0.85), 0.4)
M_BTN_G = mat("Int_Btn_Grn", (0.05, 0.6, 0.15), 0.4)
M_BTN_W = mat("Int_Btn_Wht", (0.85, 0.85, 0.85), 0.4)
M_SCREEN = mat("Int_Screen", (0.01, 0.01, 0.01), 0.15, emit=(0.15, 0.55, 1.0))
M_RUB = mat("Int_Rubber", (0.02, 0.02, 0.02), 0.85)
M_FLOOR = mat("Int_Floor", (0.18, 0.18, 0.19), 0.6)

# ---------------- STEERING WHEEL ----------------
# wheel built in local space: face plane XZ (normal -Y = towards front), then tilted back
WC = Vector((DX, -0.17, 0.665))
TILT = math.radians(22)  # top of wheel leans toward driver
root = bpy.data.objects.new("Wheel_Root", None)
coll().objects.link(root)
root.location = WC
# local -Y is the face; Z-180 turns it toward the driver (+Y); -TILT leans the top forward
root.rotation_euler = (-TILT, 0, math.pi)

def loc_child(ob):
    ob.parent = root
    return ob

# rim: flat-bottom/top D-shape (GT3 R rectangular-ish), profile as tube
R_W, R_H = 0.165, 0.125
pts = []
N = 64
for i in range(N):
    a = 2 * math.pi * i / N
    # superellipse
    c, s = math.cos(a), math.sin(a)
    x = R_W * math.copysign(abs(c) ** 0.55, c)
    z = R_H * math.copysign(abs(s) ** 0.7, s)
    pts.append((x, 0.0, z))
rim = tube("Wheel_Rim", pts, 0.017, M_ALC, cyclic=True)
rim.data.splines[0].use_cyclic_u = True
rim.scale = (1, 1.6, 1)  # oval grip section, deeper fore-aft
loc_child(rim)

# grip-hole plate (carbon face): outer outline minus two grip holes
def face_plate():
    bm = bmesh.new()
    # outer outline following rim interior
    outline = []
    for i in range(N):
        a = 2 * math.pi * i / N
        c, s = math.cos(a), math.sin(a)
        outline.append(Vector((0.94 * R_W * math.copysign(abs(c) ** 0.55, c), 0,
                               0.92 * R_H * math.copysign(abs(s) ** 0.7, s))))
    vs = [bm.verts.new(p) for p in outline]
    f = bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=[f])
    return bm
bm = face_plate()
plate = mesh_from_bm("Wheel_Plate", bm, "Interior", M_CARB)
so = plate.modifiers.new("Thick", 'SOLIDIFY'); so.thickness = 0.022; so.offset = 0
loc_child(plate); plate.location = (0, 0.01, 0)
# grip holes: boolean cutters
for side in (-1, 1):
    hc = cyl(f"Wheel_HoleCut_{side}", (side * 0.122, 0.01, 0.0), 0.034, 0.2, None, rot=(math.pi/2, 0, 0), segs=32)
    hc.scale = (0.85, 1.9, 1)  # tall slot (z after rotation uses y-scale)
    hc.parent = root; hc.hide_render = True; hc.hide_viewport = True; hc.display_type = 'WIRE'
    b = plate.modifiers.new(f"Hole{side}", 'BOOLEAN'); b.object = hc; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'
# move solidify after booleans? keep solidify first so cutters cut thick plate
bv = plate.modifiers.new("Bevel", 'BEVEL'); bv.width = 0.003; bv.segments = 2; bv.limit_method = 'ANGLE'

# dish: cone from plate back to hub (deep-dish offset toward column = +Y forward is -Y... column is in front, so +... )
# driver at +Y, column goes toward -Y. Dish pushes hub toward -Y.
hub = cyl("Wheel_Hub", (0, 0.06, 0), 0.045, 0.05, M_ALU, rot=(math.pi/2, 0, 0), segs=32, bevel=0.004)
loc_child(hub)
qr = cyl("Wheel_QuickRelease", (0, 0.105, 0), 0.032, 0.045, M_METAL, rot=(math.pi/2, 0, 0), segs=24)
loc_child(qr)
# central display on wheel
disp = box("Wheel_Display", (0, -0.016, 0.055), (0.11, 0.008, 0.045), M_SCREEN, bevel=0.003)
loc_child(disp)
# buttons in a grid on both sides + centre
btn_mats = [M_BTN_R, M_BTN_Y, M_BTN_B, M_BTN_G, M_BTN_W, M_RUB]
k = 0
for side in (-1, 1):
    for row, z in enumerate((0.065, 0.035)):
        for col, xo in enumerate((0.05, 0.075)):
            b = cyl(f"Wheel_Btn_{k}", (side * xo, -0.014, z), 0.0085, 0.012, btn_mats[k % 6],
                    rot=(math.pi/2, 0, 0), segs=16, bevel=0.002)
            loc_child(b); k += 1
    # rotary switches (knurled knobs) below
    for j, (xo, z) in enumerate(((0.06, -0.01), (0.04, -0.055), (0.085, -0.05))):
        base = cyl(f"Wheel_RotBase_{side}_{j}", (side * xo, -0.013, z), 0.016, 0.006, M_ALU, rot=(math.pi/2, 0, 0), segs=24)
        knob = cyl(f"Wheel_Rotary_{side}_{j}", (side * xo, -0.024, z), 0.011, 0.018, M_RUB, rot=(math.pi/2, 0, 0), segs=12, bevel=0.0015)
        loc_child(base); loc_child(knob)
# centre buttons below display (pit limiter, radio, drink)
for j, (x, m) in enumerate(((-0.022, M_BTN_R), (0.0, M_BTN_Y), (0.022, M_BTN_B))):
    b = cyl(f"Wheel_BtnC_{j}", (x, -0.014, -0.03), 0.009, 0.012, m, rot=(math.pi/2, 0, 0), segs=16, bevel=0.002)
    loc_child(b)
big = cyl("Wheel_BtnPit", (0, -0.014, -0.075), 0.013, 0.012, M_BTN_G, rot=(math.pi/2, 0, 0), segs=24, bevel=0.002)
loc_child(big)
# shift paddles behind the rim (toward column side)
for side in (-1, 1):
    p = box(f"Wheel_Paddle_{side}", (side * 0.13, 0.05, 0.04), (0.11, 0.006, 0.05), M_CARB, bevel=0.004)
    p.rotation_euler = (0, side * math.radians(-15), 0)
    loc_child(p)
# ---------------- COLUMN ----------------
# column axis = wheel normal (+Y local, tilted). Runs from QR to bulkhead under dash.
axis = Vector((0, -math.cos(TILT), -math.sin(TILT)))  # forward + down into the dash
p0 = WC + axis * 0.125
p1 = WC + axis * 0.52
tube("Column_Shaft", [tuple(p0), tuple(p1)], 0.022, M_METAL)
tube("Column_Shroud", [tuple(WC + axis * 0.2), tuple(WC + axis * 0.42)], 0.038, M_CARB)
cyl_m = cyl("Column_Bearing", tuple(WC + axis * 0.2), 0.042, 0.03, M_ALU, segs=24)
cyl_m.rotation_euler = Vector((0, 0, 1)).rotation_difference(axis).to_euler()
# ---------------- DASH ----------------
# dash spans cabin width, sits below windscreen base (y -0.55 z 0.86)
bm = bmesh.new()
# side section of dash (y,z) loop, extruded in x
sec = [(-0.58, 0.83), (-0.36, 0.81), (-0.30, 0.79), (-0.29, 0.62), (-0.36, 0.52), (-0.60, 0.50)]
W_D = 0.72
def ext(name, sec, x0, x1, m, bev=0.012):
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in sec]
    b = [bm.verts.new((x1, y, z)) for y, z in sec]
    n = len(sec)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(a))); bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_from_bm(name, bm, "Interior", m)
    bv = ob.modifiers.new("Bevel", 'BEVEL'); bv.width = bev; bv.segments = 3; bv.limit_method = 'ANGLE'
    return ob
ext("Dash_Main", sec, -W_D, W_D, M_CARB)
# instrument binnacle: hood over display in front of driver
ext("Dash_Binnacle", [(-0.46, 0.84), (-0.30, 0.86), (-0.25, 0.85), (-0.26, 0.80), (-0.40, 0.79)], DX - 0.17, DX + 0.17, M_CARB, 0.01)
scr = box("Dash_Display", (DX, -0.285, 0.775), (0.24, 0.012, 0.11), M_SCREEN, bevel=0.004)
scr.rotation_euler = (math.radians(-18), 0, 0)
bez = box("Dash_DisplayBezel", (DX, -0.29, 0.775), (0.27, 0.01, 0.135), M_RUB, bevel=0.005)
bez.rotation_euler = (math.radians(-18), 0, 0)
# shift-light bar on top of binnacle
for i in range(12):
    t = i / 11
    m = M_BTN_G if t < 0.4 else (M_BTN_Y if t < 0.75 else M_BTN_R)
    l = box(f"Dash_ShiftLED_{i}", (DX - 0.11 + 0.22 * t, -0.27, 0.852), (0.012, 0.006, 0.008), m)
# passenger-side switch panel blank & vents
ext("Dash_PassPanel", [(-0.33, 0.70), (-0.28, 0.70), (-0.28, 0.58), (-0.33, 0.58)], -0.55, -0.15, M_ALC, 0.004)
# ---------------- CENTRE CONSOLE ----------------
ext("Console_Body", [(-0.52, 0.66), (-0.30, 0.60), (0.05, 0.30), (0.25, 0.30), (0.25, 0.12), (-0.52, 0.12)], -0.11, 0.11, M_CARB, 0.012)
# angled switch panel on the console face (normal pointing up/back toward driver)
p_a, p_b = Vector((0, -0.30, 0.60)), Vector((0, 0.05, 0.30))
d = (p_b - p_a); mid = (p_a + p_b) / 2
ang = math.atan2(d.z, d.y)
panel = box("Console_SwitchPanel", tuple(mid + Vector((0, 0, 0.012))), (0.19, d.length * 0.82, 0.01), M_RUB, bevel=0.003)
panel.rotation_euler = (ang, 0, 0)
nrm = Vector((0, -math.sin(ang), math.cos(ang)))
if nrm.z < 0: nrm = -nrm
tang = d.normalized()
k = 0
for r in range(5):
    for c in range(3):
        pos = mid + tang * ((r - 2) * 0.075) + Vector(((c - 1) * 0.055, 0, 0)) + nrm * 0.022
        if r == 4 and c == 1:
            # rotary
            sw = cyl(f"Console_Rotary_{k}", tuple(pos + nrm * 0.008), 0.016, 0.02, M_ALU, segs=20, bevel=0.002)
        elif r == 0:
            sw = cyl(f"Console_Btn_{k}", tuple(pos), 0.012, 0.012, [M_BTN_R, M_BTN_Y, M_BTN_B][c], segs=16, bevel=0.002)
        else:
            # toggle switch with guard
            sw = box(f"Console_Toggle_{k}", tuple(pos), (0.018, 0.012, 0.012), M_RUB, bevel=0.002)
            lev = cyl(f"Console_Lever_{k}", tuple(pos + nrm * 0.018), 0.003, 0.028, M_ALU, segs=8)
            lev.rotation_euler = Vector((0, 0, 1)).rotation_difference(nrm).to_euler()
            sw.rotation_euler = (ang, 0, 0)
            k += 1; continue
        sw.rotation_euler = Vector((0, 0, 1)).rotation_difference(nrm).to_euler()
        k += 1
# fire-extinguisher pull + ignition cap
cap = cyl("Console_StartCover", tuple(Vector((0, -0.42, 0.66))), 0.02, 0.02, M_BTN_R, segs=20, bevel=0.003)
cap.rotation_euler = (math.radians(-60), 0, 0)
# sequential shifter / gear selector on console top
tube("Console_Shifter", [(0.0, 0.10, 0.30), (0.0, 0.12, 0.40)], 0.008, M_ALU)
cyl("Console_ShiftKnob", (0.0, 0.12, 0.42), 0.022, 0.04, M_RUB, segs=20, bevel=0.008)
# ---------------- FOOTWELL + PEDALS ----------------
# floor pan and angled footrest/heel plate for driver, toe board
box("Footwell_Floor", (0, -0.35, 0.10), (1.6, 1.6, 0.012), M_FLOOR)
fb = box("Footwell_Toeboard", (DX, -1.02, 0.25), (0.42, 0.012, 0.38), M_FLOOR)
fb.rotation_euler = (math.radians(-35), 0, 0)
hp = box("Footwell_HeelPlate", (DX, -0.80, 0.115), (0.34, 0.20, 0.008), M_ALU, bevel=0.002)
# side walls of the footwell (tunnel + sill)
box("Footwell_Tunnel", (0.12, -0.75, 0.20), (0.04, 0.55, 0.20), M_FLOOR, bevel=0.01)
# pedal box: floor-hinged pedals (GT3 R uses floor-mounted pedal box)
pb = box("Pedal_Box", (DX, -0.98, 0.13), (0.30, 0.09, 0.05), M_ALU, bevel=0.005)
def pedal(name, x, w, h, lean, m_pad):
    base = Vector((x, -0.96, 0.15))
    top = base + Vector((0, math.sin(lean), math.cos(lean))) * 0.17
    tube(name + "_Arm", [tuple(base), tuple(top)], 0.008, M_ALU)
    pad = box(name + "_Pad", tuple(top + Vector((0, 0.01, 0))), (w, 0.012, h), m_pad, bevel=0.004)
    pad.rotation_euler = (-lean + math.radians(-8), 0, 0)
    return pad
pedal("Pedal_Clutch", DX + 0.10, 0.06, 0.07, math.radians(25), M_ALU)
pedal("Pedal_Brake", DX - 0.005, 0.085, 0.085, math.radians(25), M_ALU)
pedal("Pedal_Throttle", DX - 0.115, 0.05, 0.13, math.radians(30), M_ALU)
# dead pedal / footrest
fr = box("Pedal_FootRest", (DX + 0.19, -0.90, 0.20), (0.07, 0.012, 0.14), M_ALU, bevel=0.003)
fr.rotation_euler = (math.radians(35), 0, 0)
result = {"wheel_centre": list(WC), "column_end": list(p1)}
