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
rig.location=(0,0,0);rig.rotation_euler=[math.radians(a) for a in (23,-28,-32)]
s.frame_set(1);bpy.context.view_layer.update()
points=[o.matrix_world @ Vector(c) for o in rig.children if o.type=='MESH' for c in o.bound_box]
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)));hi=Vector(tuple(max(p[i] for p in points) for i in range(3)));center=(lo+hi)/2
cam=s.camera;cam.animation_data_clear();cam.data.animation_data_clear();cam.location=(center.x,center.y,35);cam.rotation_euler=(0,0,0)
cam.data.type='ORTHO';cam.data.ortho_scale=max(hi.x-lo.x,hi.y-lo.y)*1.20
# A dark studio surface keeps the tiny board legible at checkout thumbnail size.
bpy.ops.mesh.primitive_plane_add(size=200,location=(center.x,center.y,lo.z-.7));ground=bpy.context.object;ground.name='Charcoal studio surface'
m=bpy.data.materials.new('Charcoal satin');m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(.014,.019,.017,1);bs.inputs['Roughness'].default_value=.48;ground.data.materials.append(m)
def light(name,loc,energy,size,color):
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=energy;o.data.shape='DISK';o.data.size=size;o.data.color=color
    o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
light('Silk softbox',(-5,7,15),4500,8,(1,.97,.88))
light('Cool edge',(9,2,8),2700,6,(.72,.87,1))
light('Firefly rim',(-7,-6,6),3200,5,(1,.72,.22))
light('Front detail',(1,-8,15),1800,9,(1,1,1))
s.world.use_nodes=True;bg=s.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.30,.36,.40,1);bg.inputs[1].default_value=.35
# Presentation finishes only; CAD and manufacturing files remain untouched.
for name in ('mat_9','mat_10'):
    p=bpy.data.materials[name].node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(.83,.53,.13,1);p.inputs['Metallic'].default_value=.85;p.inputs['Roughness'].default_value=.25
for name in ('mat_13','mat_14'):
    p=bpy.data.materials[name].node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(.008,.075,.032,1);p.inputs['Roughness'].default_value=.32
    p.inputs['Coat Weight'].default_value=.22;p.inputs['Coat Roughness'].default_value=.3
for name in ('WRL_4','WRL_5','WRL_6'):
    m=bpy.data.materials.get(name);m.animation_data_clear()
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(1,.66,.05,1)
    p.inputs['Emission Color'].default_value=(1,.63,.025,1);p.inputs['Emission Strength'].default_value=3
# Subtle bevel normals give the component edges a physical highlight.
for m in bpy.data.materials:
    if m.use_nodes and m.name.startswith(('WRL_','mat_')) and m.name not in ('mat_13','mat_14','mat_15'):
        p=m.node_tree.nodes.get('Principled BSDF')
        if p:
            bevel=m.node_tree.nodes.new('ShaderNodeBevel');bevel.inputs['Radius'].default_value=.025;bevel.samples=4
            m.node_tree.links.new(bevel.outputs['Normal'],p.inputs['Normal'])
s.use_nodes=True;tree=s.node_tree;tree.nodes.clear()
layers=tree.nodes.new('CompositorNodeRLayers');glow=tree.nodes.new('CompositorNodeGlare');glow.glare_type='FOG_GLOW';glow.quality='HIGH';glow.threshold=2;glow.mix=-.94
out=tree.nodes.new('CompositorNodeComposite');tree.links.new(layers.outputs['Image'],glow.inputs['Image']);tree.links.new(glow.outputs['Image'],out.inputs['Image'])
s.render.engine='CYCLES';s.cycles.samples=160;s.cycles.use_denoising=True
s.render.resolution_x=1536;s.render.resolution_y=1536;s.render.resolution_percentage=100
s.render.film_transparent=False;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.filepath=str(OUT/'FireFLY-checkout-icon.png')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'FireFLY-checkout-icon.blend'))
bpy.ops.render.render(write_still=True)
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94
bpy.data.images['Render Result'].save_render(str(OUT/'FireFLY-checkout-icon.jpg'),scene=s)
