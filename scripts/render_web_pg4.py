"""Render the current web GLB, keeping fabrication geometry untouched.
Blender --background --python scripts/render_web_pg4.py
"""
from pathlib import Path
import bpy,math,json,hashlib
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'website/dist/assets'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(OUT/'FireFLY.glb'))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];world={o:o.matrix_world.copy() for o in meshes}
for o in meshes:o.parent=None;o.matrix_world=world[o]
for o in list(bpy.data.objects):
 if o.type=='EMPTY':bpy.data.objects.remove(o,do_unlink=True)
rig=bpy.data.objects.new('FireFLY PG.4',None);bpy.context.collection.objects.link(rig)
for o in meshes:
 o.parent=rig;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Translation((.55,0,-.4))@Matrix.Scale(1000,4)@world[o]
for name in ('mat_13','mat_14'):
 m=bpy.data.materials.get(name);m.surface_render_method='BLENDED';m.use_transparency_overlap=False
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.012,.065,.032,1);p.inputs['Alpha'].default_value=.93;p.inputs['Roughness'].default_value=.55
p=bpy.data.materials['mat_15'].node_tree.nodes.get('Principled BSDF');p.inputs['Alpha'].default_value=1;p.inputs['Base Color'].default_value=(.035,.042,.018,1)
s=bpy.context.scene;s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=96
s.render.resolution_x=1600;s.render.resolution_y=1400;s.render.resolution_percentage=100
s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.25,.21,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.6
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
bpy.ops.object.camera_add(location=(0,0,30));cam=bpy.context.object;cam.rotation_euler=(0,0,0);cam.data.type='ORTHO';s.camera=cam
for name,loc,energy,size,color in [('Softbox',(-6,7,12),1500,10,(.9,.95,1)),('Warm rim',(7,1,7),1100,8,(1,.86,.53)),('Fill',(-5,-7,8),1100,10,(.75,.85,1))]:
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=energy;o.data.shape='DISK';o.data.size=size;o.data.color=color;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
checks={}
for name,rot in [('firefly-hero',(15,-24,-20)),('firefly-top',(0,0,0)),('firefly-bottom',(0,180,0))]:
 rig.rotation_euler=[math.radians(a) for a in rot];bpy.context.view_layer.update()
 points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
 lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)])
 cam.location.x=(lo.x+hi.x)/2;cam.location.y=(lo.y+hi.y)/2
 cam.data.ortho_scale=max(hi.x-lo.x,(hi.y-lo.y)*1600/1400)*1.20
 bounds=[world_to_camera_view(s,cam,p) for p in points]
 limits=[min(p.x for p in bounds),min(p.y for p in bounds),max(p.x for p in bounds),max(p.y for p in bounds)]
 assert min(limits[:2])>.04 and max(limits[2:])<.96,limits
 checks[name]=limits;s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
board=ROOT/'hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb'
(OUT/'board-revision.json').write_text(json.dumps({'revision':'PG.4','pcb_sha256':hashlib.sha256(board.read_bytes()).hexdigest(),'source':str(board.relative_to(ROOT)),'via_holes':'omitted only in presentation copy','framing':checks},indent=2)+'\n')
