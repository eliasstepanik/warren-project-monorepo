# Phase 2 detail pass. exec() after gt3r_body.py inside a Blender session.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

def get_coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c

def clear_coll(name):
    c = get_coll(name)
    for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
    return c

def mat(name, col, rough=0.5, metal=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    m.diffuse_color = (*col, 1)
    return m

M_BODY = bpy.data.materials['Clay_Blockout']
M_DARK = bpy.data.materials['Clay_Dark']
M_GLASS = mat('Clay_Glass', (0.015, 0.017, 0.02), 0.08)
M_LENS = mat('Clay_Lens', (0.55, 0.58, 0.62), 0.12)
M_TAIL = mat('Clay_Tail', (0.35, 0.02, 0.02), 0.2)
M_GAP = mat('Clay_Gap', (0.008, 0.008, 0.009), 0.7)
M_CARBON = mat('Clay_Carbon', (0.045, 0.045, 0.05), 0.35)

# ------------------------------------------------------------------ BVH of body (mirror+subsurf only)
BODY = bpy.data.objects['Body']
for m in list(BODY.modifiers):
    if m.type == 'BOOLEAN': BODY.modifiers.remove(m)
dg = bpy.context.evaluated_depsgraph_get()
BVH = BVHTree.FromObject(BODY, dg)

AX = {'X': Vector((1, 0, 0)), 'Y': Vector((0, 1, 0)), 'Z': Vector((0, 0, 1))}

def to3(p2, axis, sign, far=4.0):
    a, b = p2
    if axis == 'X': return Vector((sign*far, a, b))
    if axis == 'Y': return Vector((a, sign*far, b))
    return Vector((a, b, sign*far))

def cast(p2, axis, sign=1):
    o = to3(p2, axis, sign); d = -AX[axis]*sign
    loc, nor, i, dist = BVH.ray_cast(o, d)
    if loc is None: return None, None
    return loc, nor

def densify(pts, step=0.02, closed=True):
    out = []
    n = len(pts); rng = n if closed else n-1
    for i in range(rng):
        a = Vector(pts[i]); b = Vector(pts[(i+1) % n])
        k = max(1, int((b-a).length/step))
        for j in range(k): out.append(a.lerp(b, j/k))
    if not closed: out.append(Vector(pts[-1]))
    return [tuple(p) for p in out]

def roundpoly(pts, r=0.03, segs=4):
    """round corners of a closed 2D polygon. r may be a list per corner."""
    out = []; n = len(pts)
    for i in range(n):
        rr = r[i] if isinstance(r, (list, tuple)) else r
        p0, p1, p2 = Vector(pts[i-1]), Vector(pts[i]), Vector(pts[(i+1) % n])
        if rr <= 0: out.append(tuple(p1)); continue
        d0 = (p0-p1); d2 = (p2-p1)
        l = min(rr, d0.length*0.45, d2.length*0.45)
        a = p1 + d0.normalized()*l; c = p1 + d2.normalized()*l
        for s in range(segs+1):
            t = s/segs
            q = (1-t)**2*a + 2*(1-t)*t*p1 + t**2*c
            out.append(tuple(q))
    return out

def new_obj(name, me, coll, mats=()):
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    for m in mats: me.materials.append(m)
    return ob

# ------------------------------------------------------------------ projected patch (glass, lamps, grilles)
def proj_patch(name, outline, axis, sign, offset, coll, m, rings=6, mirror=False, thick=0.0, step=0.025):
    pts = densify(outline, step)
    c = Vector((0, 0))
    for p in pts: c += Vector(p)
    c /= len(pts)
    verts = []; faces = []
    def P(p2):
        loc, nor = cast(p2, axis, sign)
        if loc is None: return None
        return loc + nor*offset
    cv = P(tuple(c)); verts.append(cv)
    N = len(pts)
    for r in range(1, rings+1):
        t = r/rings
        for p in pts:
            q = c + (Vector(p)-c)*t
            v = P(tuple(q))
            verts.append(v if v is not None else cv)
    for i in range(N):
        faces.append((0, 1+i, 1+(i+1) % N))
    for r in range(1, rings):
        b0 = 1+(r-1)*N; b1 = 1+r*N
        for i in range(N):
            faces.append((b0+i, b1+i, b1+(i+1) % N, b0+(i+1) % N))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    # orient normals outward (along axis*sign)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    avg = sum((f.normal for f in bm.faces), Vector())
    if avg.dot(AX[axis]*sign) < 0:
        for f in bm.faces: f.normal_flip()
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = new_obj(name, me, coll, [m])
    if thick:
        s = ob.modifiers.new('Thick', 'SOLIDIFY'); s.thickness = thick; s.offset = -1
    if mirror:
        mm = ob.modifiers.new('Mirror', 'MIRROR')
    return ob

# ------------------------------------------------------------------ projected line (panel gaps)
def proj_curve(name, lines, coll, depth=0.0032, sink=0.0012, mirror=True):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = depth; cu.bevel_resolution = 2
    for (pts, axis, sign, closed) in lines:
        dp = densify(pts, 0.015, closed)
        world = []
        for p in dp:
            loc, nor = cast(p, axis, sign)
            if loc is None: continue
            world.append(loc - nor*sink)
        for mir in ((1, -1) if mirror else (1,)):
            sp = cu.splines.new('POLY'); sp.points.add(len(world)-1)
            for i, w in enumerate(world): sp.points[i].co = (w.x*mir, w.y, w.z, 1)
            sp.use_cyclic_u = closed
    ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); cu.materials.append(M_GAP)
    return ob

# ------------------------------------------------------------------ pocket cutter prism
CUT = bmesh.new()
def add_prism(bot, top):
    vb = [CUT.verts.new(p) for p in bot]; vt = [CUT.verts.new(p) for p in top]
    n = len(vb)
    CUT.faces.new(list(reversed(vb))); CUT.faces.new(vt)
    for i in range(n):
        j = (i+1) % n
        CUT.faces.new((vb[i], vb[j], vt[j], vt[i]))

def pocket(outline, axis, sign, depth, out=0.3, both=True, step=0.03):
    pts = densify(outline, step)
    bot = []; top = []
    for p in pts:
        loc, nor = cast(p, axis, sign)
        if loc is None:
            if not bot: raise RuntimeError('pocket ray miss at %s' % (p,))
            loc = bot[-1] + AX[axis]*sign*depth
        d = AX[axis]*sign
        bot.append(loc - d*depth); top.append(loc + d*out)
    # ensure ccw seen from outside
    for mir in ((1, -1) if both else (1,)):
        b = [Vector((v.x*mir, v.y, v.z)) for v in bot]; t = [Vector((v.x*mir, v.y, v.z)) for v in top]
        add_prism(b, t)

def box_cut(x0, x1, y0, y1, z0, z1, both=True):
    for mir in ((1, -1) if both else (1,)):
        xa, xb = sorted((x0*mir, x1*mir))
        bot = [Vector(p) for p in ((xa, y0, z0), (xb, y0, z0), (xb, y1, z0), (xa, y1, z0))]
        top = [Vector((p.x, p.y, z1)) for p in bot]
        add_prism(bot, top)

def cyl_cut(cy, cz, r, x0, x1, n=48):
    for mir in (1, -1):
        xa, xb = sorted((x0*mir, x1*mir))
        ring = [(cy + r*math.cos(2*math.pi*i/n), cz + r*math.sin(2*math.pi*i/n)) for i in range(n)]
        add_prism([Vector((xa, y, z)) for y, z in ring], [Vector((xb, y, z)) for y, z in ring])

def box_obj(name, coll, m, center, size, rot=(0, 0, 0), bevel=0.0, segs=2):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    ob = new_obj(name, me, coll, [m])
    ob.location = center; ob.scale = size; ob.rotation_euler = rot
    if bevel:
        b = ob.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = segs; b.limit_method = 'NONE'
    return ob

def apply_scale(ob):
    me = ob.data
    me.transform(Matrix.Diagonal((*ob.scale, 1))); ob.scale = (1, 1, 1)
