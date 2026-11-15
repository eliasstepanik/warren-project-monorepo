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
 # ---- nose / front (unchanged from phase 2)
 (-2.315, [(0,.13),(.50,.13),(.66,.15),(.73,.24),(.755,.38),(.745,.50),(.71,.565),(.64,.585),(.52,.585),(.44,.58),(.22,.575),(0,.574)]),
 (-2.26, [(0,0.110),(0.66,0.110),(0.83,0.125),(0.895,0.240),(0.915,0.400),(0.9,0.530),(0.855,0.630),(0.75,0.670),(0.59,0.660),(0.55,0.595),(0.25,0.582),(0,0.580)]),
 (-2.08, [(0,0.100),(0.77,0.100),(0.925,0.120),(0.97,0.250),(0.985,0.420),(0.97,0.580),(0.925,0.720),(0.805,0.778),(0.635,0.762),(0.605,0.642),(0.28,0.620),(0,0.616)]),
 (-1.72, [(0,0.100),(0.8,0.100),(0.96,0.120),(1,0.250),(1.012,0.450),(0.998,0.645),(0.955,0.795),(0.83,0.842),(0.652,0.830),(0.625,0.685),(0.3,0.658),(0,0.653)]),
 (-1.25, [(0,0.100),(0.8,0.100),(0.962,0.120),(1,0.250),(1.016,0.470),(1,0.675),(0.957,0.817),(0.835,0.865),(0.66,0.852),(0.632,0.708),(0.3,0.683),(0,0.678)]),
 (-0.86, [(0,0.090),(0.8,0.090),(0.95,0.110),(0.985,0.250),(0.996,0.470),(0.977,0.675),(0.93,0.800),(0.835,0.858),(0.68,0.852),(0.645,0.770),(0.32,0.745),(0,0.741)]),
 # ---- cabin: beltline (CR) lowered to ~0.87, tall tumblehome glass CR->CB, roof peak ~1.20 at y~0.3
 (-0.58, [(0,.09),(.78,.09),(.922,.11),(.952,.25),(.958,.47),(.942,.685),(.902,.805),(.852,.866),(.765,.872),(.675,.868),(.33,.842),(0,.836)]),
 (-0.30, [(0,.09),(.78,.09),(.912,.11),(.937,.25),(.942,.47),(.930,.685),(.897,.805),(.858,.870),(.785,.915),(.690,.975),(.34,1.018),(0,1.025)]),
 ( 0.05, [(0,.09),(.78,.09),(.910,.11),(.935,.25),(.940,.47),(.929,.69),(.894,.805),(.858,.872),(.770,1.005),(.650,1.140),(.33,1.180),(0,1.186)]),
 ( 0.42, [(0,.09),(.78,.09),(.915,.11),(.945,.25),(.952,.475),(.941,.695),(.907,.805),(.862,.876),(.765,1.010),(.635,1.150),(.32,1.192),(0,1.198)]),
 ( 0.62, [(0,.09),(.79,.09),(.935,.11),(.968,.25),(.978,.478),(.968,.70),(.937,.805),(.878,.876),(.745,.975),(.612,1.110),(.31,1.156),(0,1.162)]),
 ( 0.82, [(0,.09),(.80,.09),(.962,.11),(1.003,.25),(1.018,.48),(1.007,.70),(.977,.805),(.898,.874),(.735,.930),(.582,1.040),(.29,1.087),(0,1.092)]),
 ( 1.05, [(0,.095),(.80,.095),(.985,.115),(1.027,.255),(1.043,.49),(1.032,.70),(.997,.805),(.906,.880),(.715,.905),(.545,.965),(.27,1.000),(0,1.005)]),
 ( 1.257,[(0,.10),(.80,.10),(.990,.12),(1.032,.26),(1.048,.50),(1.037,.71),(.997,.808),(.900,.886),(.705,.878),(.505,.912),(.25,.933),(0,.937)]),
 ( 1.46, [(0,.11),(.80,.11),(.985,.125),(1.027,.265),(1.040,.50),(1.029,.71),(.986,.802),(.885,.875),(.695,.856),(.500,.870),(.25,.877),(0,.879)]),
 ( 1.66, [(0,.115),(.80,.115),(.972,.13),(1.013,.27),(1.026,.50),(1.013,.71),(.966,.792),(.862,.856),(.685,.838),(.500,.838),(.25,.841),(0,.842)]),
 ( 1.85, [(0,.13),(.79,.13),(.955,.145),(.995,.275),(1.006,.50),(.991,.70),(.945,.778),(.845,.838),(.680,.824),(.500,.823),(.25,.825),(0,.826)]),
 ( 2.05, [(0,.15),(.78,.15),(.930,.165),(.966,.28),(.976,.50),(.961,.69),(.915,.768),(.820,.822),(.670,.826),(.500,.830),(.25,.834),(0,.835)]),
 ( 2.24, [(0,.30),(.70,.30),(.850,.32),(.900,.38),(.915,.50),(.910,.68),(.872,.760),(.792,.815),(.660,.838),(.500,.848),(.25,.852),(0,.853)]),
 ( 2.30, [(0,.30),(.69,.30),(.838,.32),(.888,.38),(.903,.50),(.898,.68),(.860,.755),(.780,.808),(.650,.832),(.495,.842),(.25,.846),(0,.847)]),
]
# ---- REAR HAUNCH WIDENING (phase 3): add outward flare behind the B-pillar so the
# rear reads clearly wider than the cabin from behind (992 GT3 R ~2.05 m at the rear arches)
_HW = [(0.40, 0.0), (0.62, 0.008), (0.82, 0.020), (1.05, 0.028), (1.257, 0.030), (1.46, 0.030),
       (1.66, 0.030), (1.85, 0.030), (2.05, 0.032), (2.24, 0.034), (2.30, 0.034)]
_RW = {RK: 0.4, LS: 0.5, MW: 0.45, US: 1.2, SH: 1.6, CR: 1.3, CT: 0.5}
def _hw(y):
    if y <= _HW[0][0]: return 0.0
    for (a, da), (b, db) in zip(_HW, _HW[1:]):
        if y <= b: t = (y-a)/(b-a); t = t*t*(3-2*t); return da + (db-da)*t
    return _HW[-1][1]
KEYS = [(y, [((x + _hw(y)*_RW.get(k, 0.0)), z) for k, (x, z) in enumerate(pts)]) for y, pts in KEYS]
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
    (CR, -0.55, 0.95, 0.55),   # beltline (glass base)
    (CB, -0.20, 0.80, 0.30),   # roof drip / DLO top
    (CR, 1.90, 2.31, 0.35),    # tail top edge
    (UO, -9, 9, 0.9),          # floor edge
    (RK, -9, 9, 0.4),          # rocker
    (SH, 1.70, 2.31, 0.3),     # rear deck shoulder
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
