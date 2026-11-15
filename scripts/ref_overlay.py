# Overlay model silhouette edges onto a reference photo, aligned by two model->photo point pairs.
# exec inside Blender with the car loaded. Set OV = dict(photo, out, pairs=[((y,z),(px,py)),...], view='SIDE'|'REAR'|'FRONT')
import bpy, numpy as np, math

def _render_ortho(view, res=1600, scale=5.6, center=(0.0, 0.62)):
    sc = bpy.context.scene
    cam_d = bpy.data.cameras.new('OV_cam'); cam_d.type = 'ORTHO'; cam_d.ortho_scale = scale
    cam = bpy.data.objects.new('OV_cam', cam_d); sc.collection.objects.link(cam)
    if view == 'SIDE':   # from +X, front (-Y) on the left
        cam.location = (12, center[0], center[1]); cam.rotation_euler = (math.pi/2, 0, math.pi/2)
    elif view == 'REAR':  # from +Y looking -Y
        cam.location = (center[0], 12, center[1]); cam.rotation_euler = (math.pi/2, 0, math.pi)
    else:                 # FRONT from -Y
        cam.location = (center[0], -12, center[1]); cam.rotation_euler = (math.pi/2, 0, 0)
    old_cam = sc.camera; sc.camera = cam
    old = (sc.render.engine, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.filepath)
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'OBJECT'
    hidden = []
    for o in sc.objects:
        if o.name in ('Ground',) and not o.hide_render: o.hide_render = True; hidden.append(o)
    for i, o in enumerate(sc.objects):
        o.color = ((i*0.37) % 1, (i*0.61) % 1, (i*0.83) % 1, 1)
    sc.render.film_transparent = True
    sc.render.resolution_x = res; sc.render.resolution_y = res//2; sc.render.resolution_percentage = 100
    sc.render.filepath = '/tmp/ov_model.png'
    bpy.ops.render.render(write_still=True)
    for o in hidden: o.hide_render = False
    sc.render.engine, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.filepath = old
    sc.camera = old_cam
    bpy.data.objects.remove(cam); bpy.data.cameras.remove(cam_d)
    im = bpy.data.images.load('/tmp/ov_model.png', check_existing=False)
    a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1]
    bpy.data.images.remove(im)
    return a, res, scale, center

def overlay(photo, out, pairs, view='SIDE', crop=None, zoom=1):
    a, res, scale, center = _render_ortho(view)
    Hm, Wm = a.shape[:2]
    # model image edges
    col = a[..., :3]; al = a[..., 3]
    e = np.zeros((Hm, Wm), bool)
    d1 = np.abs(np.diff(col, axis=0)).sum(-1) > 0.08; d2 = np.abs(np.diff(col, axis=1)).sum(-1) > 0.08
    e[1:] |= d1; e[:, 1:] |= d2
    e |= (np.abs(np.diff(al, axis=0, prepend=0)) > 0.5) | (np.abs(np.diff(al, axis=1, prepend=0)) > 0.5)
    sil = (np.abs(np.diff(al, axis=0, prepend=0)) > 0.5) | (np.abs(np.diff(al, axis=1, prepend=0)) > 0.5)
    im = bpy.data.images.load(photo, check_existing=False)
    W, H = im.size
    p = np.array(im.pixels[:]).reshape(H, W, 4)[::-1].copy()
    bpy.data.images.remove(im)
    # similarity model(u,v)->photo with complex numbers, u horizontal in model render, v downward
    def m2c(pt):
        y, z = pt
        if view == 'SIDE': u = y
        elif view == 'REAR': u = -y   # pt given as (x,z): rear view, +x to the left
        else: u = y
        return complex(u, -z)
    (m0, p0), (m1, p1) = pairs
    M0, M1 = m2c(m0), m2c(m1); P0, P1 = complex(*p0), complex(*p1)
    A = (P1-P0)/(M1-M0); B = P0 - A*M0
    yy, xx = np.mgrid[0:H, 0:W]
    m = (xx + 1j*yy - B)/A
    u = m.real; v = -m.imag
    # model render pixel of (u,v): camera centre maps to image centre; ortho_scale spans width
    ppm = Wm/scale
    if view == 'SIDE': cu = center[0]
    elif view == 'REAR': cu = -center[0]
    else: cu = center[0]
    ix = np.round((u - cu)*ppm + Wm/2).astype(int); iy = np.round(Hm/2 - (v - center[1])*ppm).astype(int)
    ok = (ix >= 0) & (ix < Wm) & (iy >= 0) & (iy < Hm)
    ixc = np.clip(ix, 0, Wm-1); iyc = np.clip(iy, 0, Hm-1)
    ee = e[iyc, ixc] & ok; ss = sil[iyc, ixc] & ok
    # thicken
    ee2 = ee.copy(); ss2 = ss.copy()
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        ss2 |= np.roll(np.roll(ss, dy, 0), dx, 1)
    p[ee, :3] = [0, 1, 1]
    p[ss2, :3] = [1, 0.1, 0.1]
    if crop:
        x0, y0, x1, y1 = crop; p = p[y0:y1, x0:x1]
    if zoom > 1: p = np.repeat(np.repeat(p, zoom, 0), zoom, 1)
    p = p[::-1]
    o = bpy.data.images.new('ov', p.shape[1], p.shape[0]); o.pixels = p.ravel()
    o.filepath_raw = out; o.file_format = 'PNG'; o.save()

overlay(**OV)
