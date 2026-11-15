import bpy
exec(open('/workspace/scripts/gt3r_body.py').read())
make_body(bpy.data.collections['Body'], bpy.data.materials['Clay_Blockout'])
exec(open('/workspace/scripts/gt3r_details.py').read())
exec(open('/workspace/scripts/gt3r_build.py').read())
bpy.context.scene.cycles.samples = 128
