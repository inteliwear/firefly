#!/usr/bin/env python3
"""Render the ordered FireFLY board as a square checkout product image."""
from pathlib import Path
import bpy, math
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'renders';OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(OUT/'FireFLY-studio.blend'))
s=bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ('FONT','CURVE','LIGHT') or o.name=='Backdrop':bpy.data.objects.remove(o,do_unlink=True)
rig=bpy.data.objects['Board • animated assembly'];rig.animation_data_clear()
rig.location=(0,0,0);rig.rotation_euler=[math.radians(a) for a in (18,-23,-27)]
s.frame_set(1);bpy.context.view_layer.update()
points=[o.matrix_world @ Vector(c) for o in rig.children if o.type=='MESH' for c in o.bound_box]
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)));hi=Vector(tuple(max(p[i] for p in points) for i in range(3)));center=(lo+hi)/2
cam=s.camera;cam.animation_data_clear();cam.data.animation_data_clear();cam.location=(center.x,center.y,35);cam.rotation_euler=(0,0,0)
cam.data.type='ORTHO';cam.data.ortho_scale=max(hi.x-lo.x,hi.y-lo.y)*1.24
# Quiet warm ivory setting with a soft, physical shadow.
bpy.ops.mesh.primitive_plane_add(size=200,location=(center.x,center.y,lo.z-.35));ground=bpy.context.object;ground.name='Warm ivory studio surface'
m=bpy.data.materials.new('Warm ivory');m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(.86,.84,.76,1);bs.inputs['Roughness'].default_value=.8
bs.inputs['Emission Color'].default_value=(.86,.84,.76,1);bs.inputs['Emission Strength'].default_value=.15;ground.data.materials.append(m)
def light(name,loc,energy,size,color):
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=energy;o.data.shape='DISK';o.data.size=size;o.data.color=color
    o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
light('Large soft key',(-7,8,16),2300,11,(1,.96,.87))
light('Cool detail fill',(7,-3,13),1500,10,(.80,.90,1))
light('Gold edge rim',(-7,-7,7),1100,8,(1,.80,.42))
s.world.use_nodes=True;bg=s.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.8,.83,.86,1);bg.inputs[1].default_value=.5
led=bpy.data.materials.get('WRL_2')
if led:
    led.animation_data_clear()
    for node in led.node_tree.nodes:
        if node.type=='BSDF_PRINCIPLED':
            node.inputs['Emission Color'].default_value=(1,.72,.06,1);node.inputs['Emission Strength'].default_value=.18
s.render.engine='CYCLES';s.cycles.samples=96;s.cycles.use_denoising=True
s.render.resolution_x=1024;s.render.resolution_y=1024;s.render.resolution_percentage=100
s.render.film_transparent=False;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.filepath=str(OUT/'FireFLY-checkout-icon.png')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'FireFLY-checkout-icon.blend'))
bpy.ops.render.render(write_still=True)
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
bpy.data.images['Render Result'].save_render(str(OUT/'FireFLY-checkout-icon.jpg'),scene=s)
