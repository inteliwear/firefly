from pathlib import Path
import bpy, math
ROOT=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'renders/FireFLY-studio.blend'))
s=bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ('FONT','CURVE') or o.name=='Backdrop':bpy.data.objects.remove(o,do_unlink=True)
rig=bpy.data.objects['Board • animated assembly'];rig.animation_data_clear();rig.location=(0,0,0);rig.rotation_euler=[math.radians(a) for a in (15,-24,-20)]
cam=s.camera;cam.animation_data_clear();cam.location=(-.7,0,30);cam.rotation_euler=(0,0,0);cam.data.ortho_scale=15
s.render.resolution_x=1440;s.render.resolution_y=1200;s.render.resolution_percentage=100;s.eevee.taa_render_samples=64
s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA';s.render.image_settings.file_format='PNG'
s.render.filepath=str(ROOT/'website/dist/assets/firefly-hero.png')
bpy.ops.render.render(write_still=True)
