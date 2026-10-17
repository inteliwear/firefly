#!/usr/bin/env python3
"""Illustrative USB-C cable insertion using the unmodified FireFLY assembly.
The cable is a presentation model, not a connector fit/compliance simulation.
"""
from pathlib import Path
import bpy,math,sys,json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]; BUILD=ROOT/'.build/cable'; BUILD.mkdir(parents=True,exist_ok=True)
OUT=ROOT/'renders'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'FireFLY-studio.blend'))
s=bpy.context.scene
rig=bpy.data.objects['Board • animated assembly'];rig.animation_data_clear()
for o in list(bpy.data.objects):
    if o.type in ('FONT','CURVE','LIGHT','CAMERA') or o.name=='Backdrop':bpy.data.objects.remove(o,do_unlink=True)
s.timeline_markers.clear();s.frame_start=1;s.frame_end=264;s.render.fps=24
rig.rotation_euler=(0,0,0)
for frame,x in [(1,-6.5),(16,-6.5),(90,0),(120,0)]:
    rig.location=(x,0,0);rig.keyframe_insert('location',frame=frame)
for fc in rig.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.handle_left_type='AUTO_CLAMPED';k.handle_right_type='AUTO_CLAMPED'
def material(name,color,metal=0,rough=.4):
    m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    return m
steel=material('Cable • brushed nickel',(.48,.53,.56),.94,.27)
gold=material('Cable • gold contact springs',(.72,.42,.065),.85,.28)
rubber=material('Cable • charcoal elastomer',(.012,.016,.018),0,.48)
plastic=material('Cable • black contact insulator',(.006,.008,.009),0,.44)
seam=material('Cable • soft grey mould seam',(.025,.03,.033),0,.54)
# Fine molded texture, deliberately subtle at macro scale.
n=rubber.node_tree.nodes;l=rubber.node_tree.links;noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=14
bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.15;bump.inputs['Distance'].default_value=.018
l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs[0],n.get('Principled BSDF').inputs['Normal'])
def box(name,loc,size,mat,bevel=.05):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
    if bevel:
        m=o.modifiers.new('Soft manufactured edges','BEVEL');m.width=bevel;m.segments=5
        m=o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
    return o
def outline(width,height,r,n=16):
    pts=[]
    for y,z,a in [(width/2-r,height/2-r,0),(-width/2+r,height/2-r,90),(-width/2+r,-height/2+r,180),(width/2-r,-height/2+r,270)]:
        for i in range(n):
            t=math.radians(a+90*i/n);pts.append((y+r*math.cos(t),z+r*math.sin(t)))
    return pts
def sleeve(name,start,end,outer,inner,mat):
    a=outline(*outer);b=outline(*inner);N=len(a)
    verts=[(x,y,z) for x,loop in [(start,a),(end,a),(start,b),(end,b)] for y,z in loop]
    faces=[]
    for i in range(N):
        j=(i+1)%N
        faces.extend([(i,j,N+j,N+i),(2*N+j,2*N+i,3*N+i,3*N+j),(j,i,2*N+i,2*N+j),(N+i,N+j,3*N+j,3*N+i)])
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);me.materials.append(mat)
    for p in me.polygons:p.use_smooth=True
    be=o.modifiers.new('Small edge radius','BEVEL');be.width=.028;be.segments=3
    o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');return o
# Approximate recognizable Type-C plug shell. No proprietary cable model is used.
sleeve('USB-C cable • hollow metal shell',.72,7.35,(8.25,2.4,1.2),(7.85,2.0,1.0),steel)
sleeve('USB-C cable • insulator and tongue slot',1.12,7.4,(7.82,1.96,.98),(7.05,1.04,.24),plastic)
box('USB-C cable • rear cavity wall',(6.8,0,0),(.3,7.5,1.9),plastic,.1)
for row in [-1,1]:
    for i in range(12):
        box(f'USB-C spring contact {row:+}/{i+1}',(3.1,(i-5.5)*.5,row*.48),(3.5,.22,.075),gold,.03)
# Cable head and strain relief are larger than the board, making its scale clear.
box('Cable • rounded overmold',(13.4,0,0),(12.1,10.1,4.7),rubber,1.15)
box('Cable • neck',(20.7,0,0),(4.7,3.7,3.55),rubber,.8)
for x in [20,20.75,21.5,22.25]:
    bpy.ops.mesh.primitive_torus_add(major_radius=1.55,minor_radius=.13,major_segments=48,minor_segments=10,location=(x,0,0),rotation=(0,math.pi/2,0))
    o=bpy.context.object;o.name='Cable • strain relief rib';o.data.materials.append(seam)
# A relaxed cable curve exits the composition.
c=bpy.data.curves.new('Cable jacket path','CURVE');c.dimensions='3D';c.resolution_u=32;c.bevel_depth=1.42;c.bevel_resolution=6
sp=c.splines.new('BEZIER');sp.bezier_points.add(5)
for p,v in zip(sp.bezier_points,[(22.5,0,0),(28,0,-.12),(34,2,-.5),(38,7,-.6),(43,10,-.5),(54,10,-.4)]):
    p.co=v;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
o=bpy.data.objects.new('Cable • flexible jacket',c);bpy.context.collection.objects.link(o);c.materials.append(rubber)
# Roll the connected assembly together so the plug stays seated. Lift it clear
# of the studio surface before the underside reveal.
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0,0,0))
connected=bpy.context.object;connected.name='Connected assembly • underside reveal'
rig.parent=connected
for o in list(bpy.data.objects):
    if o.name.startswith(('USB-C ', 'Cable •')):
        o.parent=connected
for f,angle,z in [(1,0,0),(120,0,0),(150,0,6),(218,math.pi,6),(264,math.pi,6)]:
    connected.rotation_euler=(angle,0,angle);connected.location=(0,0,z)
    connected.keyframe_insert('rotation_euler',frame=f);connected.keyframe_insert('location',frame=f)
for fc in connected.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.handle_left_type='AUTO_CLAMPED';k.handle_right_type='AUTO_CLAMPED'
# Broad dark studio floor and softbox lighting.
floor=material('Studio • deep green satin',(.012,.023,.018),.18,.36)
box('Studio ground',(5,0,-2.65),(240,240,.2),floor,.0)
def area(name,loc,power,size,color,target=(7,0,0),shape='DISK',size_y=None):
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape=shape;o.data.size=size;o.data.color=color
    if size_y is not None:o.data.size_y=size_y
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
area('Studio • broad ivory key',(-10,-8,23),3000,18,(.92,.96,1),target=(0,0,0))
area('Studio • long metal reflection',(8,10,17),4000,24,(.7,.85,1),shape='RECTANGLE',size_y=4)
area('Studio • firefly rim',(12,-12,8),1800,12,(1,.7,.23),target=(2,0,0))
area('Studio • socket fill',(-15,1,5),1300,8,(.9,.95,1),target=(2,0,0))
s.world.node_tree.nodes['Background'].inputs[0].default_value=(.03,.045,.04,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.35
bpy.ops.object.camera_add(location=(-20,-29,34));cam=bpy.context.object;cam.name='Camera • insertion close-up';s.camera=cam
cam.rotation_euler=(Vector((6,0,0))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=41;cam.rotation_mode='QUATERNION'
# A gentle change in viewpoint keeps the seated shot dimensional.
for f,loc,target,scale in [(1,(-20,-29,34),(5,0,0),41),(120,(-17,-26,33),(6,0,0),37),(150,(-17,-26,39),(-1,0,6),36),(184,(0,-25,44),(0,-3,6),40),(200,(5,-20,44),(1,-1.5,6),38),(218,(8,-16,44),(1,0,6),26),(264,(8,-16,44),(1,0,6),26)]:
    cam.location=loc;cam.rotation_quaternion=(Vector(target)-cam.location).to_track_quat('-Z','Y');cam.data.ortho_scale=scale
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('ortho_scale',frame=f)
# Warm LED glow is an illustrative power-on cue, not a firmware behavior claim.
led=bpy.data.materials.get('WRL_2')
if led:
    p=led.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(1,.62,.02,1)
    for f,v in [(1,0),(92,0),(104,1.8),(120,1.8)]:p.inputs['Emission Strength'].default_value=v;p.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)
s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=48
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.film_transparent=False
for f,title in [(1,'Aligned'),(16,'Insert'),(90,'Seated'),(104,'Illustrative LED glow'),(120,'Lift connected assembly'),(150,'Rotate to underside'),(218,'Castellated pads • fully lit hold')]:s.timeline_markers.new(title,frame=f)
# Check every frame: the complete board must stay in the camera frame.
framing=[]
for frame in range(1,s.frame_end+1):
    s.frame_set(frame)
    points=[world_to_camera_view(s,cam,o.matrix_world @ Vector(c)) for o in rig.children if o.type=='MESH' for c in o.bound_box]
    bounds=[min(p.x for p in points),min(p.y for p in points),max(p.x for p in points),max(p.y for p in points)]
    framing.append({'frame':frame,'bounds':bounds})
(BUILD/'framing.json').write_text(json.dumps(framing))
clipped=[f for f in framing if min(f['bounds'][:2])<0 or max(f['bounds'][2:])>1]
if clipped:raise RuntimeError(f'Board clips frame: {clipped[:3]}')
s.frame_set(110);s.render.filepath='//../.build/cable/frame_'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'FireFLY-cable.blend'))
if '--preview' in sys.argv:
    s.render.resolution_percentage=65;s.eevee.taa_render_samples=24
    for f in [184,240]:
        s.frame_set(f);s.render.filepath=str(BUILD/f'preview-{f}.png');bpy.ops.render.render(write_still=True)
if '--render' in sys.argv:
    s.render.filepath=str(BUILD/'frame_');bpy.ops.render.render(animation=True)
if '--still' in sys.argv:
    s.render.resolution_x=3200;s.render.resolution_y=1800;s.eevee.taa_render_samples=96
    for frame,name in [(55,'FireFLY-plugging-in.png'),(110,'FireFLY-plugged-in.png'),(240,'FireFLY-connected-pads.png')]:
        s.frame_set(frame);s.render.filepath=str(OUT/name);bpy.ops.render.render(write_still=True)
