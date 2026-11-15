# Phase 2 body: lofted quad cage (right half + Mirror), creases, Subsurf, Boolean openings.
import bpy, bmesh
from mathutils import Vector

# ---------------------------------------------------------------- key stations
# half-profile points, bottom-centre -> side -> top-centre (x, z)
# 0 UC under-centre | 1 UO under-outer | 2 RK rocker | 3 LS lower side | 4 MW max width
# 5 US upper side | 6 SH shoulder | 7 CR crown/belt | 8 CT crease-top/glass-mid
# 9 CB crease-bottom/roof-edge | 10 TI top inner | 11 TC top centre
UC, UO, RK, LS, MW, US, SH, CR, CT, CB, TI, TC = range(12)
NP = 12
KEYS = [
 (-2.315, [(0,.13),(.50,.13),(.66,.15),(.73,.24),(.755,.38),(.745,.50),(.71,.565),(.64,.585),(.52,.585),(.44,.58),(.22,.575),(0,.574)]),
  ( -2.26, [(0,0.110),(0.66,0.110),(0.83,0.125),(0.895,0.240),(0.915,0.400),(0.9,0.530),(0.855,0.630),(0.75,0.670),(0.59,0.660),(0.55,0.595),(0.25,0.582),(0,0.580)]),
  ( -2.08, [(0,0.100),(0.77,0.100),(0.925,0.120),(0.97,0.250),(0.985,0.420),(0.97,0.580),(0.925,0.720),(0.805,0.778),(0.635,0.762),(0.605,0.642),(0.28,0.620),(0,0.616)]),
  ( -1.72, [(0,0.100),(0.8,0.100),(0.96,0.120),(1,0.250),(1.012,0.450),(0.998,0.645),(0.955,0.795),(0.83,0.842),(0.652,0.830),(0.625,0.685),(0.3,0.658),(0,0.653)]),
  ( -1.25, [(0,0.100),(0.8,0.100),(0.962,0.120),(1,0.250),(1.016,0.470),(1,0.675),(0.957,0.817),(0.835,0.865),(0.66,0.852),(0.632,0.708),(0.3,0.683),(0,0.678)]),
  ( -0.86, [(0,0.090),(0.8,0.090),(0.95,0.110),(0.985,0.250),(0.996,0.470),(0.977,0.675),(0.93,0.810),(0.828,0.865),(0.665,0.857),(0.64,0.760),(0.32,0.740),(0,0.736)]),
 (-0.58,  [(0,.09),(.78,.09),(.922,.11),(.952,.25),(.958,.47),(.942,.685),(.902,.825),(.822,.878),(.70,.893),(.632,.888),(.33,.862),(0,.857)]),
 (-0.30,  [(0,.09),(.78,.09),(.912,.11),(.937,.25),(.942,.47),(.930,.685),(.895,.842),(.830,.925),(.712,1.00),(.618,1.045),(.33,1.036),(0,1.031)]),
 ( 0.05,  [(0,.09),(.78,.09),(.910,.11),(.935,.25),(.940,.47),(.929,.69),(.893,.852),(.832,.94),(.728,1.07),(.602,1.176),(.32,1.212),(0,1.217)]),
 ( 0.42,  [(0,.09),(.78,.09),(.915,.11),(.942,.25),(.948,.475),(.937,.695),(.898,.856),(.836,.948),(.732,1.08),(.608,1.193),(.32,1.238),(0,1.244)]),
 ( 0.82,  [(0,.09),(.80,.09),(.948,.11),(.988,.25),(1.0,.48),(.99,.70),(.952,.842),(.865,.93),(.722,1.035),(.578,1.145),(.31,1.20),(0,1.206)]),
 ( 1.257, [(0,.10),(.80,.10),(.982,.12),(1.022,.26),(1.037,.50),(1.026,.712),(.982,.842),(.885,.905),(.722,.958),(.552,1.03),(.30,1.072),(0,1.077)]),
 ( 1.66,  [(0,.115),(.80,.115),(.972,.13),(1.016,.27),(1.031,.50),(1.021,.72),(.977,.842),(.882,.902),(.722,.936),(.552,.957),(.30,.972),(0,.975)]),
 ( 2.05,  [(0,.15),(.78,.15),(.942,.165),(.982,.28),(.996,.50),(.987,.72),(.952,.84),(.872,.902),(.722,.927),(.552,.942),(.30,.952),(0,.954)]),
 ( 2.268, [(0,.30),(.70,.30),(.862,.32),(.922,.38),(.942,.50),(.942,.72),(.922,.845),(.852,.912),(.722,.94),(.552,.955),(.30,.965),(0,.967)]),
 ( 2.300, [(0,.30),(.69,.30),(.850,.32),(.908,.38),(.928,.50),(.928,.72),(.908,.842),(.840,.905),(.712,.932),(.545,.946),(.30,.955),(0,.957)]),
]
KY = [k[0] for k in KEYS]

def pchip_coeffs(xs, ys):
    n = len(xs); h = [xs[i+1]-xs[i] for i in range(n-1)]
    d = [(ys[i+1]-ys[i])/h[i] for i in range(n-1)]
    m = [0.0]*n
    m[0] = d[0]; m[-1] = d[-1]
    for i in range(1, n-1):
        if d[i-1]*d[i] <= 0: m[i] = 0.0
        else:
            w1 = 2*h[i]+h[i-1]; w2 = h[i]+2*h[i-1]
            m[i] = (w1+w2)/(w1/d[i-1]+w2/d[i])
    return m

def pchip(xs, ys, ms, x):
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    for i in range(len(xs)-1):
        if x <= xs[i+1]: break
    h = xs[i+1]-xs[i]; t = (x-xs[i])/h
    h00 = 2*t**3-3*t**2+1; h10 = t**3-2*t**2+t; h01 = -2*t**3+3*t**2; h11 = t**3-t**2
    return h00*ys[i]+h10*h*ms[i]+h01*ys[i+1]+h11*h*ms[i+1]

_RAIL = {}
for k in range(NP):
    for c in (0, 1):
        vals = [st[1][k][c] for st in KEYS]
        _RAIL[(k, c)] = (vals, pchip_coeffs(KY, vals))

def rail(k, y):
    """(x, z) of rail k at station y (cage, before subdivision)."""
    return tuple(pchip(KY, _RAIL[(k, c)][0], _RAIL[(k, c)][1], y) for c in (0, 1))

def station_list():
    ys = []
    for i in range(len(KY)-1):
        a, b = KY[i], KY[i+1]
        n = max(1, round((b-a)/0.11))
        for j in range(n): ys.append(a+(b-a)*j/n)
    ys.append(KY[-1])
    return ys

CREASES = [  # (rail, y0, y1, value)
    (CT, -2.27, -0.62, 1.0),   # fender-tub inner edge: sharp
    (CB, -2.27, -0.62, 0.9),   # bonnet edge valley
    (CR, -0.50, 1.05, 0.45),   # beltline
    (CB, 0.0, 0.85, 0.35),     # roof drip edge
    (UO, -9, 9, 0.9),          # floor edge
    (RK, -9, 9, 0.4),          # rocker
    (SH, 1.70, 2.31, 0.6),     # rear deck shoulder
    (CR, -2.27, -1.90, 0.5),   # fender nose ridge
]

def build_body_mesh(name="Body"):
    ys = station_list()
    S = len(ys)
    verts = []
    for y in ys:
        for k in range(NP):
            x, z = rail(k, y)
            if k in (UC, TC): x = 0.0
            verts.append((x, y, z))
    idx = lambda s, k: s*NP+k
    faces = []
    for s in range(S-1):
        for k in range(NP-1):
            faces.append((idx(s, k), idx(s+1, k), idx(s+1, k+1), idx(s, k+1)))
    # end caps: ladder fill pairing k with NP-1-k
    for s, sign in ((0, -1), (S-1, 1)):
        for k in range(NP//2-1):
            q = [idx(s, k), idx(s, k+1), idx(s, NP-2-k), idx(s, NP-1-k)]
            faces.append(tuple(q) if sign < 0 else tuple(reversed(q)))
    me = bpy.data.meshes.new(name+"_cage")
    me.from_pydata(verts, [], faces)
    me.update()
    # fix cap orientation by checking normals
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y < ys[0]+1e-4 and f.normal.y > 0: f.normal_flip()
        if c.y > ys[-1]-1e-4 and f.normal.y < 0: f.normal_flip()
    # creases
    cl = bm.edges.layers.float.get('crease_edge') or bm.edges.layers.float.new('crease_edge')
    bm.verts.ensure_lookup_table()
    for e in bm.edges:
        a, b = e.verts
        ia, ib = a.index, b.index
        sa, ka = divmod(ia, NP); sb, kb = divmod(ib, NP)
        # cap ring edges
        if (sa == sb == 0 or sa == sb == S-1) and abs(ka-kb) == 1:
            e[cl] = 0.75 if sa == S-1 else 0.55
            continue
        if ka == kb and abs(sa-sb) == 1:
            ym = 0.5*(a.co.y+b.co.y)
            for (k, y0, y1, v) in CREASES:
                if k == ka and y0 <= ym <= y1: e[cl] = max(e[cl], v)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me, ys

def make_body(coll, mat):
    old = bpy.data.objects.get("Body")
    if old: bpy.data.objects.remove(old, do_unlink=True)
    me, ys = build_body_mesh()
    ob = bpy.data.objects.new("Body", me)
    coll.objects.link(ob)
    me.materials.append(mat)
    m = ob.modifiers.new("Mirror", 'MIRROR'); m.use_clip = True; m.use_mirror_merge = True; m.merge_threshold = 1e-4
    s = ob.modifiers.new("Subsurf", 'SUBSURF'); s.levels = 2; s.render_levels = 3; s.use_creases = True
    return ob
