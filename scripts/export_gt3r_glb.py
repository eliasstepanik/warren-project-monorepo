"""Phase 6 export: GT3 R car -> exports/gt3r.glb (glTF 2.0 binary).

Run inside Blender with scenes/gt3r_phase5_studio.blend open. All fixes are
in-memory, export-time conversions; the .blend is NOT saved.
  1. Rims: the Bevel modifier emits 64 NaN verts per rim (glTF exporter
     crashes on NaN). The evaluated mesh is applied and those verts dropped.
  2. Procedural Cycles shaders -> flat glTF PBR: mix-shader materials point at
     their main (coat-carrying) Principled BSDF; procedurally driven
     Base Color / Roughness / Metallic become representative constants.
"""
import bpy, bmesh, math, os

CAR = ['Body', 'Wheels', 'Aero', 'Details', 'Glass', 'Lights', 'Interior',
       'WindowFrames', 'Grilles', 'Tail']
OUT = '/workspace/exports/gt3r.glb'


def const(sock, depth=0):
    """Representative constant for a (possibly procedural) input socket."""
    if not sock.is_linked or depth > 8:
        v = sock.default_value
        return list(v) if hasattr(v, '__len__') else v
    n = sock.links[0].from_node
    def avg(a, b):
        if isinstance(a, list) and isinstance(b, list):
            return [(x + y) / 2 for x, y in zip(a, b)]
        if isinstance(a, list): return a
        if isinstance(b, list): return b
        return (a + b) / 2
    if n.type == 'MIX':
        ins = [i for i in n.inputs if i.enabled and i.name in ('A', 'B')]
        return avg(const(ins[0], depth + 1), const(ins[1], depth + 1))
    if n.type == 'MAP_RANGE':
        return (n.inputs['To Min'].default_value + n.inputs['To Max'].default_value) / 2
    if n.type == 'VALTORGB':
        e = n.color_ramp.elements
        return [sum(el.color[i] for el in e) / len(e) for i in range(4)]
    if n.type in ('RGB',):
        return list(n.outputs[0].default_value)
    if n.type == 'VALUE':
        return n.outputs[0].default_value
    return None


def flatten_material(m):
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    bs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
    if not bs:
        return None
    # main BSDF: highest coat weight, then first
    # glass: the transmissive BSDF wins; otherwise the coat-carrying one
    main = max(bs, key=lambda b: (b.inputs['Transmission Weight'].default_value,
                                  b.inputs['Coat Weight'].default_value))
    if not (out.inputs['Surface'].is_linked and out.inputs['Surface'].links[0].from_node == main):
        nt.links.new(main.outputs[0], out.inputs['Surface'])
    log = {}
    for name in ('Base Color', 'Roughness', 'Metallic', 'Emission Color'):
        s = main.inputs[name]
        if not s.is_linked:
            continue
        # keep image textures the exporter can carry directly
        if s.links[0].from_node.type == 'TEX_IMAGE':
            continue
        v = const(s)
        for l in list(s.links):
            nt.links.remove(l)
        if v is not None:
            if name in ('Base Color', 'Emission Color'):
                if not isinstance(v, list): v = [v, v, v, 1]
                s.default_value = (v + [1, 1, 1, 1])[:4] if len(v) < 4 else v[:4]
            else:
                s.default_value = v if not isinstance(v, list) else sum(v[:3]) / 3
        log[name] = s.default_value[:] if hasattr(s.default_value, '__len__') else round(s.default_value, 3)
    # bump/normal from procedurals cannot export
    if main.inputs['Normal'].is_linked and main.inputs['Normal'].links[0].from_node.type == 'BUMP':
        nt.links.remove(main.inputs['Normal'].links[0])
    return log


def fix_nan_meshes(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    fixed = {}
    for o in objs:
        if o.type != 'MESH':
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        bad = any(math.isnan(c) for v in me.vertices for c in v.co)
        e.to_mesh_clear()
        if not bad:
            continue
        me = bpy.data.meshes.new_from_object(e)
        bm = bmesh.new(); bm.from_mesh(me)
        badv = [v for v in bm.verts if any(math.isnan(c) for c in v.co)]
        bmesh.ops.delete(bm, geom=badv, context='VERTS')
        bm.to_mesh(me); bm.free()
        o.modifiers.clear(); o.data = me
        fixed[o.name] = len(badv)
    return fixed


def bake_body_livery(size=4096):
    """Apply Body modifiers, smart-UV it and bake the procedural livery base
    colour (stripes, logos, #47) into textures/baked/Body_Livery_BaseColor.png."""
    sc = bpy.context.scene
    body = bpy.data.objects['Body']
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(body.evaluated_get(dg))
    body.modifiers.clear(); body.data = me
    for o in sc.objects:
        o.select_set(False)
    body.hide_set(False); body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.003)
    bpy.ops.object.mode_set(mode='OBJECT')
    img = bpy.data.images.new('Body_Livery_BaseColor', size, size)
    nt = bpy.data.materials['Ext_Paint_Livery'].node_tree
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
    main = nt.nodes['Principled BSDF']
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(main.inputs['Base Color'].links[0].from_socket, em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    tmp = []
    for s in body.material_slots:
        if s.material and s.material.name != 'Ext_Paint_Livery':
            n2 = s.material.node_tree.nodes.new('ShaderNodeTexImage'); n2.image = img
            s.material.node_tree.nodes.active = n2; tmp.append((s.material, n2))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.render.bake.margin = 8
    bpy.ops.object.bake(type='EMIT')
    os.makedirs('/workspace/textures/baked', exist_ok=True)
    img.filepath_raw = '/workspace/textures/baked/Body_Livery_BaseColor.png'
    img.file_format = 'PNG'; img.save()
    nt.links.new(tn.outputs['Color'], main.inputs['Base Color'])
    nt.links.new(main.outputs[0], out.inputs['Surface'])
    nt.nodes.remove(em)
    for m, n in tmp:
        m.node_tree.nodes.remove(n)


DEFAULT_OVERRIDES = {
    'Ext_Paint': {'Base Color': (0.8, 0.8, 0.78, 1), 'Metallic': 0.0, 'Roughness': 0.32},
    'Ext_Paint_Livery': {'Metallic': 0.0, 'Roughness': 0.32},
    'Ext_Carbon': {'Roughness': 0.3}, 'Int_Carbon': {'Roughness': 0.35},
    'Int_SeatShell': {'Roughness': 0.4},
    'Ext_Glass_Windscreen': {'Base Color': (0.8, 0.86, 0.84, 1)},
}


def run(overrides=DEFAULT_OVERRIDES):
    objs = {o for c in CAR for o in bpy.data.collections[c].all_objects}
    bake_body_livery()
    nanfix = fix_nan_meshes(objs)
    mats = {s.material for o in objs for s in o.material_slots if s.material}
    matlog = {m.name: flatten_material(m) for m in mats if m.use_nodes}
    for name, vals in (overrides or {}).items():
        nt = bpy.data.materials[name].node_tree
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        b = out.inputs['Surface'].links[0].from_node
        for k, v in vals.items():
            b.inputs[k].default_value = v
    for o in bpy.context.scene.objects:
        o.select_set(False)
    sel = [o for o in objs if not o.hide_render and not o.hide_get()]
    for o in sel:
        o.select_set(True)
    bpy.context.view_layer.objects.active = sel[0]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=OUT, export_format='GLB', use_selection=True,
        export_apply=True, export_materials='EXPORT', export_image_format='AUTO',
        export_yup=True, export_texcoords=True, export_normals=True,
        export_cameras=False, export_lights=False)
    return {'nan_fixed': nanfix, 'exported_objects': len(sel),
            'size_bytes': os.path.getsize(OUT), 'materials': matlog}
