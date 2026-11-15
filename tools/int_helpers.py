import bpy, bmesh, math
from mathutils import Vector, Matrix

def coll(name="Interior"):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c

def mat(name, rgb, rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*emit, 1)
        p.inputs['Emission Strength'].default_value = 3.0
    m.diffuse_color = (*rgb, 1)
    return m

def wipe(prefix):
    for o in list(bpy.data.objects):
        if o.name.startswith(prefix):
            bpy.data.objects.remove(o, do_unlink=True)

def link(ob, c="Interior", m=None, parent=None):
    coll(c).objects.link(ob)
    if m is not None:
        ob.data.materials.append(m)
    if parent is not None:
        ob.parent = parent
    return ob

def mesh_from_bm(name, bm, c="Interior", m=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    return link(ob, c, m)

def box(name, loc, size, m=None, rot=(0,0,0), bevel=0.0, c="Interior", segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = mesh_from_bm(name, bm, c, m)
    ob.location = loc; ob.rotation_euler = rot
    if bevel > 0:
        b = ob.modifiers.new("Bevel", 'BEVEL'); b.width = bevel; b.segments = segs
        b.limit_method = 'ANGLE'
        for p in ob.data.polygons: p.use_smooth = True
        ob.data.shade_smooth() if hasattr(ob.data, 'shade_smooth') else None
    return ob

def cyl(name, loc, r, depth, m=None, rot=(0,0,0), segs=24, c="Interior", bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=depth)
    ob = mesh_from_bm(name, bm, c, m)
    ob.location = loc; ob.rotation_euler = rot
    if bevel > 0:
        b = ob.modifiers.new("Bevel", 'BEVEL'); b.width = bevel; b.segments = 2
        b.limit_method = 'ANGLE'
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def tube(name, pts, r, m=None, c="Interior", cyclic=False, res=4):
    """Round tube along a poly path. Corners get small bezier-like rounding via subdivided path."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_mode = 'ROUND'; cu.bevel_depth = r; cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (*co, 1)
    sp.use_cyclic_u = cyclic
    ob = bpy.data.objects.new(name, cu)
    return link(ob, c, m)

def smooth_path(pts, rad=0.06, n=5):
    """Fillet the corners of a polyline (welded-bend look)."""
    pts = [Vector(p) for p in pts]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, cc = pts[i-1], pts[i], pts[i+1]
        d1 = (a - b); d2 = (cc - b)
        r1 = min(rad, d1.length * 0.45); r2 = min(rad, d2.length * 0.45)
        p1 = b + d1.normalized() * r1; p2 = b + d2.normalized() * r2
        for k in range(n + 1):
            t = k / n
            q = (1-t)**2 * p1 + 2*(1-t)*t * b + t*t * p2
            out.append(q)
    out.append(pts[-1])
    return [tuple(p) for p in out]

def strip(name, pts, normals, width, m=None, thick=0.003, c="Interior"):
    """Flat strap along points; normals give the strap face direction."""
    bm = bmesh.new()
    pts = [Vector(p) for p in pts]
    rows = []
    for i, p in enumerate(pts):
        t = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        n = Vector(normals[i] if isinstance(normals, list) else normals).normalized()
        s = t.cross(n).normalized() * width / 2
        rows.append((bm.verts.new(p - s), bm.verts.new(p + s)))
    for i in range(len(rows) - 1):
        bm.faces.new((rows[i][0], rows[i][1], rows[i+1][1], rows[i+1][0]))
    ob = mesh_from_bm(name, bm, c, m)
    so = ob.modifiers.new("Thick", 'SOLIDIFY'); so.thickness = thick; so.offset = 0
    return ob
