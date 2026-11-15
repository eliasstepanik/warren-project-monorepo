# Rectify a side/rear photo into model coordinates with a similarity transform from two point pairs,
# draw a metric grid and optionally a model silhouette/edge overlay. exec inside Blender.
import bpy, numpy as np, math

def load_px(path):
    im = bpy.data.images.load(path, check_existing=False)
    W, H = im.size
    a = np.array(im.pixels[:]).reshape(H, W, 4)[::-1].copy()
    bpy.data.images.remove(im)
    return a

def save_px(a, path):
    o = bpy.data.images.new('tmp', a.shape[1], a.shape[0]); o.pixels = a[::-1].ravel()
    o.filepath_raw = path; o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o)

def rectify(photo, pairs, u0, u1, v0, v1, ppm=300, flip_u=False):
    """pairs: [((u,v),(px,py)),...] u horizontal model coord (side: y, rear: x), v = z; px,py photo pixels top-left origin."""
    a = load_px(photo); H, W = a.shape[:2]
    def c(u, v): return complex(-u if flip_u else u, -v)
    (m0, p0), (m1, p1) = pairs
    A = (complex(*p1)-complex(*p0))/(c(*m1)-c(*m0)); B = complex(*p0) - A*c(*m0)
    nu = int((u1-u0)*ppm); nv = int((v1-v0)*ppm)
    us = u0 + (np.arange(nu)+0.5)/ppm; vs = v1 - (np.arange(nv)+0.5)/ppm
    U, V = np.meshgrid(us, vs)
    P = A*((-U if flip_u else U) - 1j*V) + B
    x = np.clip(np.round(P.real).astype(int), 0, W-1); y = np.clip(np.round(P.imag).astype(int), 0, H-1)
    out = a[y, x].copy()
    return out, us, vs

def grid(img, us, vs, du=0.1, dv=0.05):
    """vertical lines every du (yellow at 0.5 m), horizontal every dv: red at whole 0.1 m, blue at odd 0.05, white at 0.5 m."""
    pu = (us[1]-us[0]); pv = (vs[0]-vs[1])
    for k in range(int(math.floor(us[0]/du))-1, int(math.ceil(us[-1]/du))+2):
        i = int(round((k*du-us[0])/pu - 0.5))
        if 0 <= i < len(us)-1: img[:, i:i+2, :3] = [1, 1, 0] if k % 5 == 0 else [0, 1, 1]
    for k in range(int(math.floor(vs[-1]/dv))-1, int(math.ceil(vs[0]/dv))+2):
        j = int(round((vs[0]-k*dv)/pv - 0.5))
        if 0 <= j < len(vs)-1: img[j:j+2, :, :3] = [1, 1, 1] if k % 10 == 0 else ([1, 0, 0] if k % 2 == 0 else [0.2, 0.3, 1])
    return img

def model_edges(view, us, vs):
    """workbench ortho render of the model sampled at the rectified grid -> (edge, silhouette) masks."""
    sc = bpy.context.scene
    cam_d = bpy.data.cameras.new('RC'); cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new('RC', cam_d); sc.collection.objects.link(cam)
    uc = 0.5*(us[0]+us[-1]); vc = 0.5*(vs[0]+vs[-1])
    span_u = us[-1]-us[0]; span_v = vs[0]-vs[-1]
    cam_d.ortho_scale = max(span_u, span_v)
    if view == 'SIDE':
        cam.location = (12, uc, vc); cam.rotation_euler = (math.pi/2, 0, math.pi/2)  # looks -X: +Y to the right
    elif view == 'REAR':
        cam.location = (-uc, 12, vc); cam.rotation_euler = (math.pi/2, 0, math.pi)   # looks -Y: -X to the right
    else:
        cam.location = (uc, -12, vc); cam.rotation_euler = (math.pi/2, 0, 0)
    old_cam = sc.camera; sc.camera = cam
    r = sc.render
    old = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, r.film_transparent)
    r.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'OBJECT'
    r.film_transparent = True
    r.resolution_x = len(us); r.resolution_y = len(vs); r.resolution_percentage = 100
    if span_u < span_v: pass
    r.filepath = '/tmp/rc_model.png'
    gh = []
    for o in sc.objects:
        if o.name == 'Ground' and not o.hide_render: o.hide_render = True; gh.append(o)
    for i, o in enumerate(sc.objects):
        o.color = ((i*0.37) % 1, (i*0.61) % 1, (i*0.83) % 1, 1)
    bpy.ops.render.render(write_still=True)
    for o in gh: o.hide_render = False
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, r.film_transparent = old
    sc.camera = old_cam; bpy.data.objects.remove(cam); bpy.data.cameras.remove(cam_d)
    m = load_px('/tmp/rc_model.png')
    col = m[..., :3]; al = m[..., 3]
    e = np.zeros(al.shape, bool)
    e[1:] |= np.abs(np.diff(col, axis=0)).sum(-1) > 0.08; e[:, 1:] |= np.abs(np.diff(col, axis=1)).sum(-1) > 0.08
    s = (np.abs(np.diff(al, axis=0, prepend=0)) > 0.5) | (np.abs(np.diff(al, axis=1, prepend=0)) > 0.5)
    s2 = s.copy()
    for dy, dx in ((0, 1), (1, 0)): s2 |= np.roll(np.roll(s, dy, 0), dx, 1)
    return e, s2

def compare(photo, pairs, view, u0, u1, v0, v1, out, ppm=300, edges=True, flip_u=False):
    img, us, vs = rectify(photo, pairs, u0, u1, v0, v1, ppm, flip_u)
    img = grid(img, us, vs)
    if edges:
        e, s = model_edges(view, us, vs)
        img[e, :3] = [0.1, 1.0, 0.2]; img[s, :3] = [1.0, 1.0, 0.0]
    save_px(img, out)
