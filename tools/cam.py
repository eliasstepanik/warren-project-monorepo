import bpy, sys
from mathutils import Vector
def cam(name, loc, tgt, lens=35):
    c = bpy.data.objects.get(name)
    if not c:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        env = bpy.data.collections.get("Env") or bpy.context.scene.collection
        env.objects.link(c)
    c.location = loc; c.data.lens = lens
    d = Vector(tgt) - Vector(loc)
    c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    c.data.clip_start = 0.01
    return c
