# Phase 4a — exterior materials for the GT3 R build.
# Run inside Blender with scenes/gt3r_phase4_cleanup.blend open.
import bpy, math

TEX = '/workspace/textures/livery/'
M = bpy.data.materials

# ---------------------------------------------------------------- helpers
class NT:
    def __init__(self, name):
        m = M.get(name) or M.new(name)
        m.use_nodes = True
        self.m = m; self.nt = m.node_tree; self.nt.nodes.clear()
        self.x = 0
        self.out = self.node('ShaderNodeOutputMaterial')
        self.out.location = (1400, 0)
    def node(self, t, **kw):
        n = self.nt.nodes.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def link(self, a, b): self.nt.links.new(a, b)
    def val(self, s):
        """socket or constant -> socket"""
        if isinstance(s, (int, float)):
            n = self.node('ShaderNodeValue'); n.outputs[0].default_value = s; return n.outputs[0]
        return s
    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, s in enumerate((a, b, c)):
            if s is None: continue
            if isinstance(s, (int, float)): n.inputs[i].default_value = s
            else: self.link(s, n.inputs[i])
        return n.outputs[0]
    def mix(self, fac, a, b):
        n = self.node('ShaderNodeMix', data_type='RGBA')
        for i, (sock, v) in enumerate(((n.inputs['Factor'], fac), (n.inputs[6], a), (n.inputs[7], b))):
            if isinstance(v, (int, float)): sock.default_value = v if i == 0 else (v, v, v, 1)
            elif isinstance(v, tuple): sock.default_value = v if len(v) == 4 else (*v, 1)
            else: self.link(v, sock)
        return n.outputs[2]
    def bsdf(self, **inputs):
        b = self.node('ShaderNodeBsdfPrincipled')
        for k, v in inputs.items():
            k = k.replace('_', ' ')
            if isinstance(v, (int, float)): b.inputs[k].default_value = v
            elif isinstance(v, tuple): b.inputs[k].default_value = v if len(v) != 3 or k in ('Normal', 'Tangent') else (*v, 1)
            else: self.link(v, b.inputs[k])
        return b
    def done(self, shader):
        self.link(shader.outputs[0] if hasattr(shader, 'outputs') else shader, self.out.inputs['Surface'])
        return self.m
    def obj_xyz(self):
        tc = self.node('ShaderNodeTexCoord'); sep = self.node('ShaderNodeSeparateXYZ')
        self.link(tc.outputs['Object'], sep.inputs[0]); return sep.outputs
    def normal_xyz(self):
        g = self.node('ShaderNodeNewGeometry'); sep = self.node('ShaderNodeSeparateXYZ')
        self.link(g.outputs['Normal'], sep.inputs[0]); return sep.outputs
    def smooth(self, lo, hi, x):
        n = self.node('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        n.inputs['From Min'].default_value = lo; n.inputs['From Max'].default_value = hi
        self.link(x, n.inputs['Value']); return n.outputs[0]
    def band(self, x, lo, hi, soft=0.0015):
        """1 inside [lo,hi] with anti-aliased edges"""
        a = self.smooth(lo - soft, lo + soft, x); b = self.smooth(hi - soft, hi + soft, x)
        return self.math('SUBTRACT', a, b, clamp=True)
    def decal(self, img_name, u, v, w, h):
        """u,v are centred metric coords; returns (R,G,B,A) sockets"""
        img = bpy.data.images.get(img_name) or bpy.data.images.load(TEX + img_name)
        img.colorspace_settings.name = 'Non-Color'
        cx = self.math('ADD', self.math('DIVIDE', u, w), 0.5)
        cy = self.math('ADD', self.math('DIVIDE', v, h), 0.5)
        cv = self.node('ShaderNodeCombineXYZ'); self.link(cx, cv.inputs[0]); self.link(cy, cv.inputs[1])
        t = self.node('ShaderNodeTexImage', image=img, extension='CLIP', interpolation='Cubic')
        self.link(cv.outputs[0], t.inputs[0])
        sep = self.node('ShaderNodeSeparateColor'); self.link(t.outputs['Color'], sep.inputs[0])
        a = t.outputs['Alpha']
        return (self.math('MULTIPLY', sep.outputs[0], a), self.math('MULTIPLY', sep.outputs[1], a),
                self.math('MULTIPLY', sep.outputs[2], a), a)

# ---------------------------------------------------------------- colours
WHITE   = (0.80, 0.80, 0.78)
RED     = (0.38, 0.003, 0.006)
INK     = (0.018, 0.018, 0.02)
DECALW  = (0.86, 0.86, 0.85)

# ---------------------------------------------------------------- 1. body paint
def paint(name, livery):
    t = NT(name)
    X, Y, Z = t.obj_xyz(); NX, NY, NZ = t.normal_xyz()
    # metallic flake: fine voronoi drives a tiny normal jitter + flake metallic
    tc = t.node('ShaderNodeTexCoord')
    vor = t.node('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 2600
    t.link(tc.outputs['Object'], vor.inputs['Vector'])
    flake_sep = t.node('ShaderNodeSeparateColor'); t.link(vor.outputs['Color'], flake_sep.inputs[0])
    bump = t.node('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.06
    bump.inputs['Distance'].default_value = 0.0002
    t.link(flake_sep.outputs[0], bump.inputs['Height'])
    flake_met = t.math('MULTIPLY', t.math('POWER', flake_sep.outputs[1], 6), 0.55)
    # orange-peel on the clearcoat: large soft noise
    nz = t.node('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 2
    t.link(tc.outputs['Object'], nz.inputs['Vector'])
    cb = t.node('ShaderNodeBump'); cb.inputs['Strength'].default_value = 0.012
    cb.inputs['Distance'].default_value = 0.0005
    t.link(nz.outputs['Fac'], cb.inputs['Height'])

    col = WHITE
    rough_extra = None
    if livery:
        ax = t.math('ABSOLUTE', X)
        sgn = t.math('SIGN', X)
        top = t.smooth(0.35, 0.55, NZ)
        side = t.math('MULTIPLY', t.smooth(0.45, 0.65, t.math('MULTIPLY', NX, sgn)), t.smooth(0.83, 0.87, ax))
        # twin centre stripes over nose, roof and deck
        s1 = t.band(ax, 0.075, 0.175); s2 = t.band(ax, 0.195, 0.212)
        stripes_red = t.math('MULTIPLY', s1, top); stripes_ink = t.math('MULTIPLY', s2, top)
        # red sill line
        sill = t.math('MULTIPLY', t.band(Z, 0.228, 0.248, 0.001), side)
        c = t.mix(stripes_red, WHITE, RED)
        c = t.mix(stripes_ink, c, INK)
        c = t.mix(sill, c, RED)
        # side decals: u reads front->back correctly from either side
        def side_uv(cy, cz):
            return t.math('MULTIPLY', sgn, t.math('SUBTRACT', Y, cy)), t.math('SUBTRACT', Z, cz)
        # door number panel (field ink, number white, ring red)
        u, v = side_uv(-0.06, 0.555)
        r_, g_, b_, a_ = t.decal('num47.png', u, v, 0.50, 0.375)
        c = t.mix(t.math('MULTIPLY', a_, side), c, INK)
        c = t.mix(t.math('MULTIPLY', g_, side), c, DECALW)
        c = t.mix(t.math('MULTIPLY', b_, side), c, RED)
        # PORSCHE sill lettering
        u, v = side_uv(-0.06, 0.300)
        r_, g_, b_, a_ = t.decal('porsche.png', u, v, 0.96, 0.12)
        c = t.mix(t.math('MULTIPLY', g_, side), c, INK)
        # sponsor block on rear quarter
        u, v = side_uv(-0.56, 0.505)
        r_, g_, b_, a_ = t.decal('sponsor.png', u, v, 0.27, 0.09)
        c = t.mix(t.math('MULTIPLY', r_, side), c, RED)
        c = t.mix(t.math('MULTIPLY', g_, side), c, DECALW)
        # bonnet number (read from the front of the car): u=-x, v=y
        bonnet = top
        r_, g_, b_, a_ = t.decal('num47.png', X, t.math('ADD', Y, 1.42), 0.40, 0.30)
        c = t.mix(t.math('MULTIPLY', a_, bonnet), c, INK)
        c = t.mix(t.math('MULTIPLY', g_, bonnet), c, DECALW)
        c = t.mix(t.math('MULTIPLY', b_, bonnet), c, RED)
        col = c
    b = t.bsdf(Base_Color=col, Metallic=flake_met, Roughness=0.32, Specular_IOR_Level=0.5,
               Coat_Weight=1.0, Coat_Roughness=0.025, Coat_IOR=1.5)
    t.link(bump.outputs['Normal'], b.inputs['Normal'])
    t.link(cb.outputs['Normal'], b.inputs['Coat Normal'])
    return t.done(b)

# ---------------------------------------------------------------- 2. carbon
def carbon(name, decal=None, S=110.0):
    t = NT(name)
    X, Y, Z = t.obj_xyz(); NX, NY, NZ = t.normal_xyz()
    def weave(u, v):
        su = t.math('MULTIPLY', u, S); sv = t.math('MULTIPLY', v, S)
        i = t.math('FLOOR', su); j = t.math('FLOOR', sv)
        k = t.math('FLOORED_MODULO', t.math('ADD', i, j), 4)
        weft = t.math('LESS_THAN', k, 2)
        fu = t.math('FRACT', su); fv = t.math('FRACT', sv)
        hu = t.math('SINE', t.math('MULTIPLY', fu, math.pi))
        hv = t.math('SINE', t.math('MULTIPLY', fv, math.pi))
        h = t.math('ADD', t.math('MULTIPLY', hu, t.math('SUBTRACT', 1, weft)), t.math('MULTIPLY', hv, weft))
        return weft, t.math('SQRT', h)
    ax, ay, az = (t.math('ABSOLUTE', n) for n in (NX, NY, NZ))
    wx = t.math('MULTIPLY', t.math('GREATER_THAN', t.math('SUBTRACT', ax, ay), 0), t.math('GREATER_THAN', t.math('SUBTRACT', ax, az), 0))
    wy = t.math('MULTIPLY', t.math('SUBTRACT', 1, wx), t.math('GREATER_THAN', t.math('SUBTRACT', ay, az), 0))
    wz = t.math('SUBTRACT', t.math('SUBTRACT', 1, wx), wy)
    fX, hX = weave(Y, Z); fY, hY = weave(X, Z); fZ, hZ = weave(X, Y)
    def blend3(a, b, c):
        return t.math('ADD', t.math('ADD', t.math('MULTIPLY', wx, a), t.math('MULTIPLY', wy, b)), t.math('MULTIPLY', wz, c))
    weft = blend3(fX, fY, fZ); h = blend3(hX, hY, hZ)
    # tangent along the fibre direction of each tow
    tx = t.math('ADD', t.math('MULTIPLY', wy, fY), t.math('MULTIPLY', wz, fZ))
    ty = t.math('ADD', t.math('MULTIPLY', wx, fX), t.math('MULTIPLY', wz, t.math('SUBTRACT', 1, fZ)))
    tz = t.math('ADD', t.math('MULTIPLY', wx, t.math('SUBTRACT', 1, fX)), t.math('MULTIPLY', wy, t.math('SUBTRACT', 1, fY)))
    tan = t.node('ShaderNodeCombineXYZ')
    for s, i in ((tx, 0), (ty, 1), (tz, 2)): t.link(s, tan.inputs[i])
    base = t.mix(weft, (0.030, 0.031, 0.034), (0.012, 0.012, 0.014))
    rough = t.math('ADD', 0.30, t.math('MULTIPLY', weft, 0.14))
    bump = t.node('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35
    bump.inputs['Distance'].default_value = 0.0006
    t.link(h, bump.inputs['Height'])
    if decal:
        img, cy, cz, w, hh = decal
        sgn = t.math('SIGN', X)
        outer = t.smooth(0.4, 0.6, t.math('MULTIPLY', NX, sgn))
        u = t.math('MULTIPLY', sgn, t.math('SUBTRACT', Y, cy)); v = t.math('SUBTRACT', Z, cz)
        r_, g_, b_, a_ = t.decal(img, u, v, w, hh)
        base = t.mix(t.math('MULTIPLY', g_, outer), base, DECALW)
        rough = t.mix(t.math('MULTIPLY', g_, outer), rough, 0.35)
    b = t.bsdf(Base_Color=base, Metallic=0.0, Roughness=rough, Anisotropic=0.75,
               Specular_IOR_Level=0.5, Coat_Weight=1.0, Coat_Roughness=0.03, Coat_IOR=1.5)
    t.link(tan.outputs[0], b.inputs['Tangent'])
    t.link(bump.outputs['Normal'], b.inputs['Normal'])
    return t.done(b)

# ---------------------------------------------------------------- 3. tyre
def tyre():
    t = NT('Ext_Tyre')
    X, Y, Z = t.obj_xyz(); NX, NY, NZ = t.normal_xyz()
    side = t.smooth(0.55, 0.8, t.math('ABSOLUTE', NX))
    r = t.math('SQRT', t.math('ADD', t.math('MULTIPLY', Y, Y), t.math('MULTIPLY', Z, Z)))
    ring = t.band(r, 0.272, 0.300, 0.002)            # moulded lettering band on sidewall
    tc = t.node('ShaderNodeTexCoord')
    nz = t.node('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; nz.inputs['Detail'].default_value = 6
    t.link(tc.outputs['Object'], nz.inputs['Vector'])
    rough = t.math('ADD', 0.80, t.math('MULTIPLY', t.math('SUBTRACT', nz.outputs['Fac'], 0.5), 0.18))
    rough = t.mix(side, rough, 0.66)
    rough = t.mix(t.math('MULTIPLY', ring, side), rough, 0.5)
    base = t.mix(side, (0.022, 0.022, 0.023), (0.032, 0.032, 0.033))
    base = t.mix(t.math('MULTIPLY', ring, side), base, (0.05, 0.05, 0.05))
    bump = t.node('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.15
    t.link(nz.outputs['Fac'], bump.inputs['Height'])
    b = t.bsdf(Base_Color=base, Roughness=rough, Specular_IOR_Level=0.35)
    t.link(bump.outputs['Normal'], b.inputs['Normal'])
    return t.done(b)

# ---------------------------------------------------------------- simple ones
def simple(name, **kw):
    t = NT(name); return t.done(t.bsdf(**kw))

def glass(name, banner=False):
    t = NT(name)
    g = t.bsdf(Base_Color=(0.80, 0.86, 0.84), Roughness=0.0, IOR=1.45, Transmission_Weight=1.0,
               Specular_IOR_Level=0.5)
    sh = g.outputs[0]
    # light-path trick: shadows pass through tinted glass so the cabin isn't black
    lp = t.node('ShaderNodeLightPath')
    tr = t.node('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (0.55, 0.6, 0.58, 1)
    mx = t.node('ShaderNodeMixShader')
    t.link(lp.outputs['Is Shadow Ray'], mx.inputs[0]); t.link(sh, mx.inputs[1]); t.link(tr.outputs[0], mx.inputs[2])
    sh = mx.outputs[0]
    if banner:
        X, Y, Z = t.obj_xyz()
        band = t.smooth(1.111, 1.114, Z)
        r_, g_, b_, a_ = t.decal('motorsport.png', X, t.math('SUBTRACT', Z, 1.139), 0.80, 0.042)
        col = t.mix(g_, (0.012, 0.012, 0.014), DECALW)
        ban = t.bsdf(Base_Color=col, Roughness=0.35, Coat_Weight=1.0, Coat_Roughness=0.0)
        m2 = t.node('ShaderNodeMixShader')
        t.link(band, m2.inputs[0]); t.link(sh, m2.inputs[1]); t.link(ban.outputs[0], m2.inputs[2])
        sh = m2.outputs[0]
    t.link(sh, t.out.inputs['Surface'])
    return t.m

def emissive(name, col, strength, lens_tint):
    t = NT(name)
    b = t.bsdf(Base_Color=lens_tint, Roughness=0.08, Coat_Weight=1.0, Coat_Roughness=0.0,
               Emission_Color=col, Emission_Strength=strength)
    return t.done(b)

# ---------------------------------------------------------------- build
paint('Ext_Paint_Livery', True)
paint('Ext_Paint', False)
carbon('Ext_Carbon')
carbon('Ext_Carbon_Endplate', decal=('motorsport.png', 1.97, 1.13, 0.62, 0.062))
tyre()
simple('Ext_Rim_Gunmetal', Base_Color=(0.075, 0.078, 0.085), Metallic=1.0, Roughness=0.42,
       Anisotropic=0.3, Coat_Weight=0.4, Coat_Roughness=0.15)
glass('Ext_Glass')
glass('Ext_Glass_Windscreen', banner=True)
simple('Ext_Chrome', Base_Color=(0.92, 0.92, 0.93), Metallic=1.0, Roughness=0.04)
simple('Ext_DarkMetal_Mesh', Base_Color=(0.07, 0.07, 0.075), Metallic=1.0, Roughness=0.42)
simple('Ext_Duct_Black', Base_Color=(0.012, 0.012, 0.013), Roughness=0.7)
simple('Ext_Frit', Base_Color=(0.01, 0.01, 0.01), Roughness=0.45, Specular_IOR_Level=0.5)
simple('Ext_Rubber_Seal', Base_Color=(0.015, 0.015, 0.016), Roughness=0.75)
simple('Ext_PanelGap', Base_Color=(0.006, 0.006, 0.006), Roughness=0.9)
simple('Ext_Gloss_Black', Base_Color=(0.008, 0.008, 0.009), Roughness=0.15, Coat_Weight=1.0, Coat_Roughness=0.02)
simple('Ext_Mirror_Glass', Base_Color=(0.85, 0.87, 0.9), Metallic=1.0, Roughness=0.0)
emissive('Ext_Headlight_LED', (1.0, 0.97, 0.92), 40.0, (0.9, 0.9, 0.9))
emissive('Ext_Taillight_Red', (1.0, 0.02, 0.01), 25.0, (0.35, 0.0, 0.0))
emissive('Ext_RainLight_Red', (1.0, 0.02, 0.01), 12.0, (0.35, 0.0, 0.0))
# headlight cover lens: clear PC lens, very slight blue
t = NT('Ext_Lens_Clear')
t.done(t.bsdf(Base_Color=(0.95, 0.97, 1.0), Roughness=0.0, IOR=1.49, Transmission_Weight=1.0))

# ---------------------------------------------------------------- assign
def setmat(names, mat):
    for n in names:
        o = bpy.data.objects[n]
        if not o.material_slots:
            o.data.materials.append(M[mat])
        for s in o.material_slots:
            s.material = M[mat]

O = bpy.data.objects
assign = {
    'Ext_Paint_Livery': ['Body'],
    'Ext_Paint': ['Arch_Lip_F', 'Arch_Lip_R'],
    'Ext_Carbon': ['Front_Splitter', 'Splitter_Fence_L', 'Splitter_Fence_R', 'Canard_Lower', 'Canard_Upper',
                   'Side_Skirt', 'Side_Skirt.001', 'Rear_Diffuser', 'Rear_Wing_Main', 'Rear_Wing_Flap',
                   'Wing_Gurney', 'Wing_Gurney.001', 'Swan_Neck_L', 'Swan_Neck_R', 'Tail_DuckLip',
                   'Tail_Valance', 'Mirror_Housing', 'Mirror_Stalk'] + [f'Diffuser_Strake_{i}' for i in range(6)],
    'Ext_Carbon_Endplate': ['Wing_Endplate_L', 'Wing_Endplate_R'],
    'Ext_Tyre': ['FL_Tire', 'FR_Tire', 'RL_Tire', 'RR_Tire'],
    'Ext_Rim_Gunmetal': ['FL_Rim', 'FR_Rim', 'RL_Rim', 'RR_Rim'],
    'Ext_Glass': ['Glass_Door', 'Glass_Quarter', 'Glass_Rear'],
    'Ext_Glass_Windscreen': ['Glass_Windscreen'],
    'Ext_Mirror_Glass': ['Mirror_Glass'],
    'Ext_Frit': [n for n in O.keys() if n.startswith('Frit_')],
    'Ext_Rubber_Seal': [n for n in O.keys() if n.startswith('Seal_')],
    'Ext_PanelGap': ['Gaps_Bonnet', 'Gaps_Decklid', 'Gaps_RearBumper', 'Gaps_Side'],
    'Ext_DarkMetal_Mesh': [n for n in O.keys() if n.startswith('Grille_') and n.endswith('_Mesh')],
    'Ext_Duct_Black': [n for n in O.keys() if n.startswith('Grille_') and (n.endswith('_Duct') or n.endswith('_Back'))],
    'Ext_Chrome': ['Bonnet_Pin_L', 'Bonnet_Pin_R', 'Headlight_Bezel', 'Headlight_Projector'],
    'Ext_Gloss_Black': ['Door_Handle', 'Tail_LightBar_Housing', 'Tail_PlatePanel'],
    'Ext_Headlight_LED': [f'Headlight_DRL_{i}' for i in range(4)],
    'Ext_Lens_Clear': ['Headlight_Lens'],
    'Ext_Taillight_Red': ['Tail_LightBar_Lens', 'Tail_Lamp_L', 'Tail_Lamp_R'],
    'Ext_RainLight_Red': ['Rear_Fog'],
}
for mat, names in assign.items():
    setmat(names, mat)
# Body slot 2 (gap) -> real gap material
O['Body'].material_slots[1].material = M['Ext_PanelGap']
O['Cutters'].material_slots[0].material = M['Ext_PanelGap']

bpy.context.scene.cycles.samples = 128
result = {k: len(v) for k, v in assign.items()}
