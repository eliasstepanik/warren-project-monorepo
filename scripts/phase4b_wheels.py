import bpy, bmesh, math
from mathutils import Vector
D=bpy.data; M=D.materials
D.objects['Cabin_Fill'].data.energy=9; D.objects['Cabin_Fill_Foot'].data.energy=3

def lathe(bm, prof, segs=96, closed=True):
    rings=[]
    for i in range(segs):
        a=2*math.pi*i/segs; ca,sa=math.cos(a),math.sin(a)
        rings.append([bm.verts.new((x, r*ca, r*sa)) for (r,x) in prof])
    n=len(prof); faces=[]
    for i in range(segs):
        A=rings[i]; B=rings[(i+1)%segs]
        rng = n if closed else n-1
        for j in range(rng):
            k=(j+1)%n
            faces.append(bm.faces.new((A[j],A[k],B[k],B[j])))
    return faces

def prism(bm, sides, r, x0, x1, rot=0.0):
    a=[bm.verts.new((x0, r*math.cos(rot+2*math.pi*i/sides), r*math.sin(rot+2*math.pi*i/sides))) for i in range(sides)]
    b=[bm.verts.new((x1, r*math.cos(rot+2*math.pi*i/sides), r*math.sin(rot+2*math.pi*i/sides))) for i in range(sides)]
    fs=[bm.faces.new(a[::-1]), bm.faces.new(b)]
    for i in range(sides):
        j=(i+1)%sides; fs.append(bm.faces.new((a[i],a[j],b[j],b[i])))
    return fs

def spoke(bm, ang, O, w_hub, w_rim, r0=0.062, r1=0.226, steps=10, depth=0.030):
    u=Vector((0,math.cos(ang),math.sin(ang))); t=Vector((0,-math.sin(ang),math.cos(ang)))
    secs=[]
    for i in range(steps+1):
        s=i/steps; r=r0+(r1-r0)*s
        xf=O-0.058+0.050*(s**0.8)          # concave dish: hub sits deep, spoke rises to the lip
        w=w_hub+(w_rim-w_hub)*s
        w=w*(1+0.45*max(0,s-0.8)/0.2)       # flare into the rim
        wf=w*0.6                            # chamfered front face
        c=u*r
        X=lambda d: Vector((d,0,0))
        pts=[c+t*(-wf/2)+X(xf), c+t*(wf/2)+X(xf),
             c+t*(w/2)+X(xf-depth*0.4), c+t*(w/2)+X(xf-depth),
             c+t*(-w/2)+X(xf-depth), c+t*(-w/2)+X(xf-depth*0.4)]
        secs.append([bm.verts.new(p) for p in pts])
    n=6
    for i in range(steps):
        A,B=secs[i],secs[i+1]
        for j in range(n):
            k=(j+1)%n; bm.faces.new((A[j],B[j],B[k],A[k]))
    bm.faces.new(secs[0][::-1]); bm.faces.new(secs[-1])

def arc_block(bm, r0,r1,x0,x1,a0,a1,segs=14):
    vs=[]
    for i in range(segs+1):
        a=a0+(a1-a0)*i/segs; ca,sa=math.cos(a),math.sin(a)
        vs.append([bm.verts.new((x,r*ca,r*sa)) for (r,x) in [(r0,x0),(r1,x0),(r1,x1),(r0,x1)]])
    for i in range(segs):
        A,B=vs[i],vs[i+1]
        for j in range(4):
            k=(j+1)%4; bm.faces.new((A[j],A[k],B[k],B[j]))
    bm.faces.new(vs[0]); bm.faces.new(vs[-1][::-1])

def finish(bm, me, s):
    if s<0:
        for v in bm.verts: v.co.x=-v.co.x
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=True
    me.set_sharp_from_angle(angle=math.radians(40))

def link(name, me, loc, mats, coll):
    o=D.objects.get(name)
    if o is None:
        o=D.objects.new(name, me); coll.objects.link(o)
    else:
        old=o.data; o.data=me
        if old.users==0: D.meshes.remove(old)
    o.location=loc
    o.data.materials.clear()
    for m in mats: o.data.materials.append(m)
    return o

def newmat(name):
    m=M.get(name) or M.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); out.location=(700,0)
    b=nt.nodes.new('ShaderNodeBsdfPrincipled'); b.location=(400,0); nt.links.new(b.outputs[0],out.inputs[0])
    tc=nt.nodes.new('ShaderNodeTexCoord'); tc.location=(-1200,0)
    return m,nt,b,tc
def mn(nt,op,a=None,b=None):
    n=nt.nodes.new('ShaderNodeMath'); n.operation=op
    for i,v in enumerate((a,b)):
        if v is None: continue
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        else: nt.links.new(v,n.inputs[i])
    return n.outputs[0]

# disc: slotted cast iron with concentric pad-wear anisotropy + heat tint
m,nt,b,tc=newmat('Ext_BrakeDisc')
sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sx.inputs[0])
ang=mn(nt,'ARCTAN2',sx.outputs['Z'],sx.outputs['Y'])
r=mn(nt,'SQRT',mn(nt,'ADD',mn(nt,'MULTIPLY',sx.outputs['Y'],sx.outputs['Y']),mn(nt,'MULTIPLY',sx.outputs['Z'],sx.outputs['Z'])))
ph=mn(nt,'ADD',mn(nt,'MULTIPLY',ang,36/(2*math.pi)),mn(nt,'MULTIPLY',r,60))
slot=mn(nt,'LESS_THAN',mn(nt,'FRACT',ph),0.07)
band=mn(nt,'MULTIPLY',mn(nt,'GREATER_THAN',r,0.128),mn(nt,'LESS_THAN',r,0.17))
slotm=mn(nt,'MULTIPLY',slot,band)
grooves=mn(nt,'MULTIPLY',mn(nt,'SINE',mn(nt,'MULTIPLY',r,4000)),0.04)
h=mn(nt,'SUBTRACT',grooves,slotm)
bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=0.7; bp.inputs['Distance'].default_value=0.002
nt.links.new(h,bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=25; nt.links.new(tc.outputs['Object'],nz.inputs['Vector'])
ht=mn(nt,'MULTIPLY',mn(nt,'MULTIPLY',mn(nt,'SUBTRACT',r,0.12),12),nz.outputs['Fac'])
mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.clamp_factor=True
mx.inputs[6].default_value=(0.22,0.22,0.23,1); mx.inputs[7].default_value=(0.22,0.14,0.10,1)
nt.links.new(ht,mx.inputs['Factor'])
mx2=nt.nodes.new('ShaderNodeMix'); mx2.data_type='RGBA'; mx2.inputs[7].default_value=(0.02,0.02,0.022,1)
nt.links.new(mx.outputs[2],mx2.inputs[6]); nt.links.new(slotm,mx2.inputs['Factor'])
nt.links.new(mx2.outputs[2],b.inputs['Base Color'])
tg=nt.nodes.new('ShaderNodeTangent'); tg.direction_type='RADIAL'; tg.axis='X'
nt.links.new(tg.outputs[0],b.inputs['Tangent'])
b.inputs['Metallic'].default_value=1.0; b.inputs['Roughness'].default_value=0.38; b.inputs['Anisotropic'].default_value=0.8

m,nt,b,tc=newmat('Ext_DiscBell')
b.inputs['Base Color'].default_value=(0.03,0.03,0.035,1); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=0.3

m,nt,b,tc=newmat('Ext_Caliper_Red')
nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=300; nt.links.new(tc.outputs['Object'],nz.inputs['Vector'])
bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=0.05; nt.links.new(nz.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
b.inputs['Base Color'].default_value=(0.62,0.02,0.015,1); b.inputs['Roughness'].default_value=0.35
b.inputs['Coat Weight'].default_value=0.8; b.inputs['Coat Roughness'].default_value=0.12

m,nt,b,tc=newmat('Ext_WheelNut')
b.inputs['Base Color'].default_value=(0.55,0.53,0.5,1); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=0.2
tg=nt.nodes.new('ShaderNodeTangent'); tg.direction_type='RADIAL'; tg.axis='X'; nt.links.new(tg.outputs[0],b.inputs['Tangent'])
b.inputs['Anisotropic'].default_value=0.6

gun=M['Ext_Rim_Gunmetal']; nut=M['Ext_WheelNut']
coll=D.collections['Wheels']
info={}
# rim extents recorded from the blockout (outer face / inner face, along outward axis)
EXT={'FL':(0.1325,-0.1125),'FR':(0.1325,-0.1125),'RL':(0.1425,-0.1225),'RR':(0.1425,-0.1225)}
for w in ['FL','FR','RL','RR']:
    rim=D.objects[f'{w}_Rim']; loc=rim.location.copy()
    s=1 if loc.x>0 else -1
    O,I=EXT[w]
    front = w[0]=='F'
    bm=bmesh.new()
    R=0.2365; Ri=0.2215
    prof=[(R,O),(R,I),(Ri+0.006,I),(Ri,I+0.012),(Ri,O-0.028),(Ri+0.004,O-0.016),(0.2265,O-0.006),(0.2275,O)]
    lathe(bm,prof,120)
    lathe(bm,[(0.050,O-0.040),(0.066,O-0.044),(0.080,O-0.056),(0.086,O-0.075),(0.086,O-0.105),(0.050,O-0.105)],64)
    for k in range(10):
        spoke(bm, 2*math.pi*k/10+math.pi/2, O, 0.046, 0.034, depth=0.036)
    nf=[]
    nf+=lathe(bm,[(0.052,O-0.046),(0.052,O-0.040),(0.034,O-0.040),(0.034,O-0.046)],48)
    nf+=prism(bm,6,0.040,O-0.040,O-0.014)
    nf+=lathe(bm,[(0.025,O-0.014),(0.022,O-0.004),(0.012,O-0.002),(0.0,O-0.002),(0.0,O-0.014)],32)
    for f in nf: f.material_index=1
    me=D.meshes.new(f'{w}_Rim_GT3R'); finish(bm,me,s)
    ro=link(f'{w}_Rim',me,loc,[gun,nut],coll)
    if 'Bevel' not in ro.modifiers:
        bv=ro.modifiers.new('Bevel','BEVEL'); bv.width=0.0015; bv.segments=2; bv.limit_method='ANGLE'; bv.angle_limit=math.radians(35)
    # disc
    dr = 0.190 if front else 0.178
    dx0,dx1 = O-0.125, O-0.157
    bm=bmesh.new()
    lathe(bm,[(dr,dx0),(dr,dx1),(0.118,dx1),(0.118,dx0)],128)
    me=D.meshes.new(f'{w}_Disc_M'); finish(bm,me,s)
    link(f'{w}_BrakeDisc',me,loc,[M['Ext_BrakeDisc']],coll)
    bm=bmesh.new()
    lathe(bm,[(0.125,dx0+0.004),(0.125,O-0.102),(0.088,O-0.100),(0.088,O-0.106),(0.119,O-0.108),(0.119,dx0+0.004)],64)
    me=D.meshes.new(f'{w}_Bell_M'); finish(bm,me,s)
    link(f'{w}_DiscBell',me,loc,[M['Ext_DiscBell']],coll)
    # caliper, trailing edge (behind the axle, upper rear quadrant)
    ca=math.radians(20); span=math.radians(34 if front else 28)
    a0,a1=ca-span,ca+span
    bm=bmesh.new()
    rin=dr-0.055; rout=dr+0.020
    arc_block(bm,rin,rout,dx0+0.024,dx0+0.003,a0,a1)
    arc_block(bm,rin+0.01,rout,dx1-0.003,dx1-0.020,a0,a1)
    arc_block(bm,dr+0.004,rout,dx1-0.003,dx0+0.003,a0+0.06,a1-0.06,10)
    me=D.meshes.new(f'{w}_Caliper_M'); finish(bm,me,s)
    o=link(f'{w}_Caliper',me,loc,[M['Ext_Caliper_Red']],coll)
    if 'Bevel' not in o.modifiers:
        bv=o.modifiers.new('Bevel','BEVEL'); bv.width=0.004; bv.segments=3; bv.limit_method='ANGLE'
    info[w]=dict(verts=len(ro.data.vertices))
result=info
