# Phase 2 build: run with gt3r_body.py + gt3r_details.py already exec'd.
import bpy, bmesh, math
from mathutils import Vector

DET = clear_coll('Details')
GLS = clear_coll('Glass')
LGT = clear_coll('Lights')
AERO = get_coll('Aero')

# ================================================================== GLASS (dark, 2 mm proud of the body)
ws = roundpoly([(-0.575, -0.545), (0.575, -0.545), (0.505, -0.03), (-0.505, -0.03)], [0.07, 0.07, 0.10, 0.10])
proj_patch('Glass_Windscreen', ws, 'Z', 1, 0.002, GLS, M_GLASS, rings=8)
rg = roundpoly([(-0.50, 0.62), (0.50, 0.62), (0.40, 1.20), (-0.40, 1.20)], [0.10, 0.10, 0.07, 0.07])
proj_patch('Glass_Rear', rg, 'Z', 1, 0.002, GLS, M_GLASS, rings=8)
# 992 DLO measured from side reference (rectified, wheel centres at +-1.23)
door_glass = roundpoly([(-0.50, 0.888), (0.375, 0.884), (0.395, 1.062), (0.10, 1.083), (-0.10, 1.068), (-0.30, 0.99)], [0.015, 0.02, 0.03, 0.10, 0.08, 0.04])
proj_patch('Glass_Door', door_glass, 'X', 1, 0.002, GLS, M_GLASS, rings=5, mirror=True)
# quarter glass: lower edge kicks up toward the rear into a rounded tip under the falling roof
q_glass = roundpoly([(0.455, 0.884), (0.78, 0.890), (0.98, 0.905), (1.10, 0.928), (1.175, 0.958), (1.06, 0.975), (0.80, 1.005), (0.60, 1.040), (0.465, 1.058)],
                    [0.02, 0.0, 0.06, 0.04, 0.015, 0.06, 0.12, 0.06, 0.02])
proj_patch('Glass_Quarter', q_glass, 'X', 1, 0.002, GLS, M_GLASS, rings=5, mirror=True)

# ================================================================== CUTTERS (one boolean, both sides)
CUT.clear() if hasattr(CUT, 'clear') else None
# wheel arches -> proper tubs (cylinder walls become the arch liners)
cyl_cut(-1.23, 0.352, 0.375, 0.64, 1.4)
cyl_cut(1.23, 0.367, 0.392, 0.64, 1.4)
# opening behind rear wheel (rear bumper cut-out, exposes the tyre)
box_cut(0.80, 1.4, 1.50, 1.92, 0.13, 0.47)
# front fender exit behind the front wheel
pocket(roundpoly([(-0.86, 0.22), (-0.74, 0.22), (-0.74, 0.60), (-0.84, 0.66)], 0.015), 'X', 1, 0.06)
# rear quarter intake ahead of the rear wheel
pocket(roundpoly([(0.50, 0.50), (0.74, 0.47), (0.74, 0.80), (0.58, 0.79)], [0.03, 0.02, 0.02, 0.04]), 'X', 1, 0.07)
# front fender louvres (top of each front tub)
for i in range(6):
    y = -1.13 + i*0.058
    pocket(roundpoly([(0.69, y), (0.925, y+0.012), (0.925, y+0.040), (0.69, y+0.028)], 0.008), 'Z', 1, 0.035, step=0.02)
# bonnet radiator exit vent
pocket(roundpoly([(-0.26, -1.86), (0.26, -1.86), (0.22, -1.72), (-0.22, -1.72)], 0.03), 'Z', 1, 0.05, both=False)
# front intakes: central + two side
pocket(roundpoly([(-0.45, 0.16), (0.45, 0.16), (0.47, 0.43), (-0.47, 0.43)], 0.04), 'Y', -1, 0.12, both=False)
pocket(roundpoly([(0.535, 0.16), (0.775, 0.16), (0.80, 0.30), (0.765, 0.42), (0.555, 0.43)], [0.03, 0.03, 0.04, 0.03, 0.03]), 'Y', -1, 0.10)
# headlight pockets (992 oval, top of each tub)
HL = []
for i in range(36):
    a = 2*math.pi*i/36
    HL.append((0.680 + 0.132*math.cos(a), 0.662 + 0.094*math.sin(a)))
pocket(HL, 'Y', -1, 0.022, step=0.03)
# rear light bar recess + lower rear vents
pocket(roundpoly([(-0.86, 0.815), (0.86, 0.815), (0.86, 0.855), (-0.86, 0.855)], 0.015), 'Y', 1, 0.025, both=False, step=0.04)
pocket(roundpoly([(0.30, 0.40), (0.80, 0.40), (0.84, 0.64), (0.30, 0.64)], 0.03), 'Y', 1, 0.09)
# door handle recess
pocket(roundpoly([(0.07, 0.808), (0.23, 0.808), (0.23, 0.838), (0.07, 0.838)], 0.012), 'X', 1, 0.015, step=0.015)

bmesh.ops.recalc_face_normals(CUT, faces=CUT.faces)
bmesh.ops.triangulate(CUT, faces=CUT.faces)
cme = bpy.data.meshes.new('Cutters'); CUT.to_mesh(cme)
for n in ('Cutters',):
    o = bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o, do_unlink=True)
cut_ob = new_obj('Cutters', cme, get_coll('Helpers'), [M_GAP])
cut_ob.hide_render = True; cut_ob.display_type = 'WIRE'; cut_ob.hide_viewport = True
for n in ('Cutter_FL', 'Cutter_FR', 'Cutter_RL', 'Cutter_RR'):
    o = bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o, do_unlink=True)
BODY.data.materials.append(M_GAP)
b = BODY.modifiers.new('Openings', 'BOOLEAN'); b.object = cut_ob; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'
b.material_mode = 'TRANSFER'; b.use_self = True
BODY.modifiers['Subsurf'].render_levels = 2

# ================================================================== ARCH LIPS (flared roll around each opening)
def arch_lip(name, cy, cz, R, a0, a1):
    verts = []; cols = 0; nrow = 4; n = 72
    for i in range(n+1):
        a = math.radians(a0 + (a1-a0)*i/n)
        ca, sa = math.cos(a), math.sin(a)
        b0, n0 = cast((cy + (R+0.004)*ca, cz + (R+0.004)*sa), 'X', 1)
        b2, n2 = cast((cy + (R+0.024)*ca, cz + (R+0.024)*sa), 'X', 1)
        b3, n3 = cast((cy + (R+0.055)*ca, cz + (R+0.055)*sa), 'X', 1)
        if None in (b0, b2, b3): continue
        col = [Vector((b0.x - 0.035, cy + R*ca, cz + R*sa)),
               Vector((b0.x + 0.010, cy + R*ca, cz + R*sa)),
               b2 + n2*0.011,
               b3 + n3*0.0008]
        verts.extend(col); cols += 1
    faces = []
    for c in range(cols-1):
        for r in range(nrow-1):
            i0 = c*nrow+r
            faces.append((i0, i0+nrow, i0+nrow+1, i0+1))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = new_obj(name, me, DET, [M_BODY])
    s = ob.modifiers.new('Thick', 'SOLIDIFY'); s.thickness = 0.004; s.offset = 1
    ob.modifiers.new('Mirror', 'MIRROR')
    return ob
arch_lip('Arch_Lip_F', -1.23, 0.352, 0.375, -32, 212)
arch_lip('Arch_Lip_R', 1.23, 0.367, 0.392, 14, 215)

# ================================================================== LIGHTS
# headlight lens sits 8 mm inside the pocket mouth, DRL bars + bezel ring on top
hl_in = [(0.680 + 0.124*math.cos(2*math.pi*i/36), 0.662 + 0.086*math.sin(2*math.pi*i/36)) for i in range(36)]
proj_patch('Headlight_Lens', hl_in, 'Y', -1, -0.012, LGT, M_LENS, rings=6, mirror=True)
for k, (dx, dz) in enumerate([(-0.055, 0.032), (0.055, 0.032), (-0.055, -0.032), (0.055, -0.032)]):
    cx, cz = 0.680 + dx*1.05, 0.662 + dz*1.05
    bar = roundpoly([(cx-0.026, cz-0.006), (cx+0.026, cz-0.006), (cx+0.026, cz+0.006), (cx-0.026, cz+0.006)], 0.005, 2)
    proj_patch('Headlight_DRL_%d' % k, bar, 'Y', -1, -0.009, LGT, M_DARK, rings=2, mirror=True, step=0.01)
proj_patch('Headlight_Projector', [(0.680 + 0.030*math.cos(2*math.pi*i/20), 0.662 + 0.030*math.sin(2*math.pi*i/20)) for i in range(20)],
           'Y', -1, -0.008, LGT, M_DARK, rings=3, mirror=True, step=0.01)
proj_curve('Headlight_Bezel', [(HL, 'Y', -1, True)], LGT, depth=0.0028, sink=0.0)
# rear light bar (full width, 992 style) + brake lamp ends wrapping the corners
lb = roundpoly([(-0.85, 0.820), (0.85, 0.820), (0.85, 0.850), (-0.85, 0.850)], 0.012)
proj_patch('Rear_LightBar', lb, 'Y', 1, -0.012, LGT, M_TAIL, rings=3, step=0.03)
proj_patch('Rear_Lamp_End', roundpoly([(0.66, 0.775), (0.86, 0.785), (0.86, 0.812), (0.66, 0.806)], 0.01), 'Y', 1, 0.002, LGT, M_TAIL, rings=3, mirror=True, step=0.02)
proj_patch('Rear_Fog', roundpoly([(-0.05, 0.30), (0.05, 0.30), (0.05, 0.36), (-0.05, 0.36)], 0.01), 'Y', 1, 0.002, LGT, M_TAIL, rings=2, step=0.01)

# ================================================================== PANEL GAPS
door = [(-0.72, 0.22), (-0.72, 0.84), (-0.535, 0.868), (-0.11, 1.095), (0.15, 1.105), (0.425, 1.085), (0.43, 0.88), (0.41, 0.60), (0.40, 0.22)]
lines = [(roundpoly(door, [0.02, 0.05, 0.04, 0.10, 0.06, 0.03, 0.02, 0.04, 0.02], 3), 'X', 1, True)]
lines.append(([(0.41, 0.885), (0.425, 1.07)], 'X', 1, False))          # B-pillar seal
lines.append(([(-1.66, 0.74), (-1.71, 0.45), (-1.68, 0.15)], 'X', 1, False))  # front bumper / fender seam
lines.append(([(1.95, 0.80), (1.95, 0.48)], 'X', 1, False))           # rear quarter / bumper seam
proj_curve('Gaps_Side', lines, DET)
bonnet = [(-0.635, -0.66), (0.635, -0.66), (0.640, -1.30), (0.620, -1.85), (0.545, -2.07), (0.30, -2.17), (-0.30, -2.17), (-0.545, -2.07), (-0.620, -1.85), (-0.640, -1.30)]
deck = [(-0.46, 1.25), (0.46, 1.25), (0.53, 1.60), (0.56, 2.20), (-0.56, 2.20), (-0.53, 1.60)]
proj_curve('Gaps_Bonnet', [(roundpoly(bonnet, 0.06, 3), 'Z', 1, True)], DET, mirror=False)
proj_curve('Gaps_Decklid', [(roundpoly(deck, 0.06, 3), 'Z', 1, True)], DET, mirror=False)
proj_curve('Gaps_RearBumper', [([(-0.86, 0.72), (0.86, 0.72)], 'Y', 1, False)], DET, mirror=False)
# bonnet pins
for x in (-0.36, 0.36):
    proj_patch('Bonnet_Pin_%s' % ('L' if x < 0 else 'R'), [(x + 0.03*math.cos(2*math.pi*i/16), -2.02 + 0.045*math.sin(2*math.pi*i/16)) for i in range(16)],
               'Z', 1, 0.0015, DET, M_DARK, rings=2, step=0.01)

# ================================================================== DOOR HANDLES + MIRRORS
loc, nor = cast((0.15, 0.823), 'X', 1)
h = box_obj('Door_Handle', DET, M_DARK, (loc.x - 0.006, 0.15, 0.823), (0.012, 0.13, 0.018), bevel=0.004)
h.modifiers.new('Mirror', 'MIRROR').mirror_object = BODY

def mirror_obj():
    loc, nor = cast((-0.36, 0.90), 'X', 1)
    root = loc
    # housing: beveled box, rounded with subsurf, tapered forward
    me = bpy.data.meshes.new('Mirror_Housing')
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 0.185; v.co.y *= 0.085; v.co.z *= 0.095
        if v.co.y < 0: v.co.z *= 0.82; v.co.x *= 0.92   # front tapers
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.018, segments=2, affect='EDGES')
    bm.to_mesh(me); bm.free()
    ob = new_obj('Mirror_Housing', me, DET, [M_BODY])
    ob.location = (root.x + 0.165, -0.39, 0.975); ob.rotation_euler = (0, 0, math.radians(-6))
    ob.modifiers.new('Sub', 'SUBSURF').levels = 2
    for p in me.polygons: p.use_smooth = True
    ob.modifiers.new('Mirror', 'MIRROR').mirror_object = bpy.data.objects['Body']
    # glass on the rear face
    g = box_obj('Mirror_Glass', DET, M_GLASS, (root.x + 0.165, -0.39 + 0.0435, 0.975), (0.165, 0.004, 0.075), bevel=0.012)
    g.modifiers.new('Mirror', 'MIRROR').mirror_object = bpy.data.objects['Body']
    # stalk from door top to housing (swept forward)
    s = box_obj('Mirror_Stalk', DET, M_DARK, ((root.x + root.x + 0.09)/2, -0.37, 0.925), (0.11, 0.035, 0.016), rot=(0, math.radians(-28), 0), bevel=0.006)
    s.modifiers.new('Mirror', 'MIRROR').mirror_object = bpy.data.objects['Body']
mirror_obj()

# ================================================================== AERO REFINEMENT (carbon)
def poly_extrude(name, coll, m, pts2, plane, z0, thick, mirror=False, bevel=0.003):
    """extrude closed polygon: plane 'XY' (pts (x,y), thickness up in z), 'YZ' (pts (y,z), thickness in x at z0=x)."""
    bm = bmesh.new()
    vs = []
    for a, b in pts2:
        co = (a, b, z0) if plane == 'XY' else (z0, a, b)
        vs.append(bm.verts.new(co))
    f = bm.faces.new(vs)
    vec = (0, 0, thick) if plane == 'XY' else (thick, 0, 0)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)], vec=vec)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    old = bpy.data.objects.get(name)
    if old: bpy.data.objects.remove(old, do_unlink=True)
    ob = new_obj(name, me, coll, [m])
    if bevel:
        bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = bevel; bv.segments = 2; bv.limit_method = 'ANGLE'
    if mirror: ob.modifiers.new('Mirror', 'MIRROR')
    return ob

# splitter: full-width carbon blade, extends 10 cm past the nose
sp = [(0.0, -2.425), (0.70, -2.415), (0.88, -2.36), (0.955, -2.25), (0.965, -1.86), (0.88, -1.78), (0.0, -1.78)]
sp = sp + [(-x, y) for x, y in reversed(sp[1:-1])]
poly_extrude('Front_Splitter', AERO, M_CARBON, roundpoly(sp, [0, 0.05, 0.08, 0.06, 0.03, 0.03, 0, 0.03, 0.03, 0.06, 0.08, 0.05], 3), 'XY', 0.068, 0.018)
for side, x in (('L', -0.958), ('R', 0.946)):
    poly_extrude('Splitter_Fence_' + side, AERO, M_CARBON,
                 roundpoly([(-2.30, 0.086), (-1.84, 0.086), (-1.84, 0.21), (-2.05, 0.21), (-2.30, 0.13)], [0.01, 0.01, 0.02, 0.06, 0.03], 3), 'YZ', x, 0.012)
# dive planes: two per corner, swept and tilted, rooted on the bumper surface
def canard(name, y0, z0, chord, span, tilt):
    loc, nor = cast((y0, z0), 'X', 1)
    rx = (loc.x if loc is not None else 0.88) - 0.03
    pts = [(rx, 0), (rx + span, 0.07), (rx + span, 0.07 + chord*0.45), (rx, chord)]
    ob = poly_extrude(name, AERO, M_CARBON, roundpoly(pts, [0, 0.02, 0.02, 0], 2), 'XY', 0, 0.007, mirror=True, bevel=0.002)
    ob.location = (0, y0, z0); ob.rotation_euler.x = math.radians(tilt)
    return ob
for n in ('Canard_L0', 'Canard_L1', 'Canard_R0', 'Canard_R1'):
    o = bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o, do_unlink=True)
canard('Canard_Lower', -2.27, 0.31, 0.17, 0.13, 10)
canard('Canard_Upper', -2.18, 0.43, 0.15, 0.10, 12)
# side skirts: carbon sill with outward flick, tapered into the arches
for n in ('Side_Skirt_L', 'Side_Skirt_R'):
    o = bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o, do_unlink=True)
sec = [(0.80, 0.062), (0.995, 0.062), (1.008, 0.074), (0.985, 0.088), (0.958, 0.105), (0.948, 0.205), (0.90, 0.205), (0.80, 0.12)]
ys = [(-0.86, 0.6), (-0.80, 1.0), (0.78, 1.0), (0.84, 0.6)]
bm = bmesh.new(); rings = []
for y, sc in ys:
    rings.append([bm.verts.new((0.80 + (x-0.80)*sc if x > 0.9 else x, y, z)) for x, z in sec])
for a, b2 in zip(rings[:-1], rings[1:]):
    n = len(sec)
    for i in range(n):
        bm.faces.new((a[i], a[(i+1) % n], b2[(i+1) % n], b2[i]))
bm.faces.new(rings[0]); bm.faces.new(list(reversed(rings[-1])))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('Side_Skirt'); bm.to_mesh(me); bm.free()
sk = new_obj('Side_Skirt', me, AERO, [M_CARBON]); sk.modifiers.new('Mirror', 'MIRROR')
bv = sk.modifiers.new('Bevel', 'BEVEL'); bv.width = 0.004; bv.segments = 2; bv.limit_method = 'ANGLE'
# diffuser: curved ramp with side walls + 6 shaped strakes
for o in [o for o in bpy.data.objects if o.name.startswith('Diffuser_Strake') or o.name == 'Rear_Diffuser']:
    bpy.data.objects.remove(o, do_unlink=True)
ramp = [(1.50, 0.072), (1.75, 0.085), (1.95, 0.12), (2.12, 0.18), (2.26, 0.25), (2.34, 0.295)]
bm = bmesh.new(); rows = []
for y, z in ramp:
    rows.append([bm.verts.new((x, y, z)) for x in (-0.80, -0.40, 0.0, 0.40, 0.80)])
for a, b2 in zip(rows[:-1], rows[1:]):
    for i in range(4): bm.faces.new((a[i], a[i+1], b2[i+1], b2[i]))
me = bpy.data.meshes.new('Rear_Diffuser'); bm.to_mesh(me); bm.free()
df = new_obj('Rear_Diffuser', me, AERO, [M_CARBON])
s = df.modifiers.new('Thick', 'SOLIDIFY'); s.thickness = 0.012
for i, x in enumerate((-0.80, -0.50, -0.17, 0.17, 0.50, 0.80)):
    prof = [(1.62, 0.066)] + [(y, z + 0.004) for y, z in ramp if y > 1.62] + [(2.34, 0.066)]
    prof = [(1.62, 0.066), (1.75, 0.089), (1.95, 0.124), (2.12, 0.184), (2.26, 0.254), (2.34, 0.299), (2.36, 0.066)]
    poly_extrude('Diffuser_Strake_%d' % i, AERO, M_CARBON, roundpoly(prof, [0.02, 0, 0, 0, 0, 0.01, 0.01], 2), 'YZ', x - 0.006, 0.012, bevel=0.002)

# rear wing: keep elements, add gurney, shaped endplates with bevel, smooth airfoils
for n in ('Rear_Wing_Main', 'Rear_Wing_Flap'):
    o = bpy.data.objects[n]
    for p in o.data.polygons: p.use_smooth = True
    if not o.modifiers.get('Bevel'):
        bv = o.modifiers.new('Bevel', 'BEVEL'); bv.width = 0.003; bv.segments = 2; bv.limit_method = 'ANGLE'
    o.data.materials[0] = M_CARBON
for side, x in (('L', -0.962), ('R', 0.950)):
    o = bpy.data.objects.get('Wing_Endplate_' + side)
    if o: bpy.data.objects.remove(o, do_unlink=True)
    ep = roundpoly([(1.60, 1.10), (1.80, 0.98), (2.30, 0.98), (2.33, 1.31), (2.24, 1.32), (1.66, 1.30)], [0.03, 0.10, 0.03, 0.02, 0.02, 0.05], 3)
    poly_extrude('Wing_Endplate_' + side, AERO, M_CARBON, ep, 'YZ', x, 0.012, bevel=0.003)
flap = bpy.data.objects['Rear_Wing_Flap']
fv = [flap.matrix_world @ v.co for v in flap.data.vertices]
te = max(fv, key=lambda v: v.y)
box_obj('Wing_Gurney', AERO, M_CARBON, (0, te.y - 0.002, te.z + 0.010), (1.89, 0.004, 0.022), bevel=0.0015)
for n in ('Swan_Neck_L', 'Swan_Neck_R'):
    bpy.data.objects[n].data.materials[0] = M_CARBON
result = {'cut_faces': len(cme.polygons)}
