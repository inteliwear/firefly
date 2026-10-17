#!/usr/bin/env python3
"""Build the editable FireFLY studio film. Run with Blender --background --python.
Export the current GLB first with export_web_model.py --output .build/blender/FireFLY.glb.
Use -- --preview for selected frames; -- --render for the complete PNG sequence.
"""
from pathlib import Path
import bpy, math, sys, json
from mathutils import Matrix, Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'renders'; OUT.mkdir(exist_ok=True)
FRAMES=ROOT/'.build/blender/frames'; FRAMES.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'.build/blender/FireFLY.glb'))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
transforms={o:o.matrix_world.copy() for o in meshes}
for o in meshes: o.parent=None; o.matrix_world=transforms[o]
for o in list(bpy.context.scene.objects):
    if o.type=='EMPTY': bpy.data.objects.remove(o,do_unlink=True)
rig=bpy.data.objects.new('Board • animated assembly',None); bpy.context.collection.objects.link(rig)
for o in meshes:
    o.parent=rig
    o.matrix_parent_inverse=Matrix.Identity(4)
    o.matrix_basis=Matrix.Translation((.55,0,-.4)) @ Matrix.Scale(1000,4) @ transforms[o]
# Leave manufactured geometry untouched. The imported copy omits presentation via holes.
# Continuous alpha blending avoids stochastic speckles in the thin solder mask.
for name in ('mat_13','mat_14'):
    m=bpy.data.materials.get(name)
    m.surface_render_method='BLENDED'
    m.use_transparency_overlap=False
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.012,.065,.032,1)
    bs.inputs['Alpha'].default_value=.93
    bs.inputs['Roughness'].default_value=.55
m=bpy.data.materials.get('mat_15')
m.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=1
m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.035,.042,.018,1)
rig.location=(-4.6,0,0)
for frame,angles in [(1,(14,-20,-15)),(80,(8,-10,-8)),(158,(8,170,8)),(242,(0,180,0)),(318,(14,345,-12)),(432,(8,355,-4))]:
    rig.rotation_euler=[math.radians(v) for v in angles]; rig.keyframe_insert('rotation_euler',frame=frame)
scene=bpy.context.scene
scene.render.engine='CYCLES'; scene.cycles.samples=24
# Eevee keeps this portable and renders the short film quickly on the local GPU.
scene.render.engine='BLENDER_EEVEE_NEXT'; scene.eevee.taa_render_samples=64
scene.render.resolution_x=1920; scene.render.resolution_y=1080; scene.render.resolution_percentage=100
scene.render.fps=24; scene.frame_start=1; scene.frame_end=432
scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGB'
scene.render.film_transparent=False
scene.world.color=(.025,.025,.025)
scene.world.use_nodes=True; scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.035,.055,.045,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.5
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
bpy.ops.object.camera_add(location=(0,0,32)); cam=bpy.context.object; cam.name='Camera • full device framing'
cam.data.type='ORTHO'; cam.data.ortho_scale=25; cam.data.lens=50; scene.camera=cam
# Default camera local -Z points directly toward the artwork plane.
cam.rotation_euler=(0,0,0)
def area(name,loc,energy,size,color):
    bpy.ops.object.light_add(type='AREA',location=loc); o=bpy.context.object; o.name=name
    o.data.energy=energy; o.data.shape='DISK'; o.data.size=size; o.data.color=color
    o.rotation_euler=(Vector((-4.6,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
area('Key • large softbox',(-8,5,12),1800,9,(.88,.95,1))
area('Gold rim',(2,-2,8),1300,7,(1,.77,.35))
area('Soft fill',(-10,-7,5),1000,8,(.6,.82,.76))
area('Underside rim',(-4,3,-8),1200,8,(.8,.87,1))
# A large background plane with a soft, teal-black radial gradient.
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-12)); bg=bpy.context.object; bg.name='Backdrop'
mat=bpy.data.materials.new('Midnight • radial gradient'); mat.use_nodes=True; n=mat.node_tree.nodes; n.clear(); l=mat.node_tree.links
tex=n.new('ShaderNodeTexCoord'); dist=n.new('ShaderNodeVectorMath'); dist.operation='DISTANCE'; dist.inputs[1].default_value=(.475,.5,0)
l.new(tex.outputs['Generated'],dist.inputs[0]); ramp=n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=0
ramp.color_ramp.elements[0].color=(.027,.043,.033,1); ramp.color_ramp.elements[1].position=.10; ramp.color_ramp.elements[1].color=(.0018,.003,.0025,1)
l.new(dist.outputs['Value'],ramp.inputs[0]); em=n.new('ShaderNodeEmission'); l.new(ramp.outputs[0],em.inputs[0]); output=n.new('ShaderNodeOutputMaterial'); l.new(em.outputs[0],output.inputs[0]); bg.data.materials.append(mat)
WHITE=(.82,.89,.83,1); MUTED=(.31,.42,.35,1); GOLD=(1,.73,.035,1)
def emission(name,color,strength=1):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=color; e.inputs[1].default_value=strength
    o=n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0],o.inputs[0]); return m
white=emission('Ivory typography',WHITE); muted=emission('Sage typography',MUTED); gold=emission('Firefly yellow',GOLD)
font=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial.ttf')
bold=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
def text(name,body,x,y,size,material=white,heavy=False):
    c=bpy.data.curves.new(name,'FONT'); c.body=body; c.font=bold if heavy else font; c.size=size; c.space_character=1.08
    o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o); o.location=(x,y,8); c.materials.append(material); return o
text('Edition','F I R E F L Y    /    H A R D W A R E   S T U D Y',-11.4,5.85,.18,muted)
text('Brand','FireFLY',2.7,3.25,1.4,white,True)
text('Dimensions','10 × 10 mm   /   0.8 mm PCB',2.78,2.45,.27,muted)
text('Footer','DESIGNED TO MAKE SMALL THINGS GLOW.',2.78,-5.45,.18,muted)
text('Device caption','CASTELLATED EDITION',-9.5,-5.6,.20,gold)
def line(name,points,material,radius=.012,parent=None):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=radius; c.bevel_resolution=3
    s=c.splines.new('POLY'); s.points.add(len(points)-1)
    for p,co in zip(s.points,points):p.co=(*co,1)
    o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o); c.materials.append(material); o.parent=parent; return o
line('Editorial rule',[(2.78,1.92,8),(10.8,1.92,8)],muted,.008)
def visibility(objects,start,end):
    for o in objects:
        # Fade annotations in and out instead of snapping between chapters.
        m=o.data.materials[0].copy(); o.data.materials[0]=m
        n=m.node_tree.nodes; l=m.node_tree.links
        output=next(nod for nod in n if nod.type=='OUTPUT_MATERIAL')
        source=output.inputs[0].links[0].from_socket
        mix=n.new('ShaderNodeMixShader'); transparent=n.new('ShaderNodeBsdfTransparent')
        l.new(transparent.outputs[0],mix.inputs[1]); l.new(source,mix.inputs[2]); l.new(mix.outputs[0],output.inputs[0])
        m.surface_render_method='BLENDED'
        for f,a in [(start,0),(start+9,1),(end-9,1),(end,0)]:
            mix.inputs[0].default_value=a; mix.inputs[0].keyframe_insert('default_value',frame=f)
        for f,v in [(1,True),(start,False),(end,False),(end+1,True)]:
            if f==1 and start==1:v=False
            o.hide_render=v; o.keyframe_insert('hide_render',frame=f)
phases=[(1,103,'01   /   TOP SIDE','Small. Bright. Capable.','A USB microcontroller, two RGB LEDs,\nand a boot button. All on one side.'),
(104,200,'02   /   BOTTOM SIDE','Touch meets copper.','A central capacitive touch electrode.\nA clean underside, ready to interact.'),
(201,277,'03   /   EDGE CONTACTS','Made to connect.','Eight castellated contacts.\nFive GPIOs, VCC, BAT and GND.'),
(278,352,'04   /   LIGHT','Two points of light.','Two independently controlled RGB LEDs.\nTiny hardware, expressive possibilities.'),
(353,432,'05   /   CORE','Plug in. Make something.','CH32X035 at the heart.\nUSB through the PCB itself.')]
for start,end,kicker,heading,body in phases:
    scene.timeline_markers.new(kicker,frame=start)
    objects=[text(kicker,kicker,2.78,1.1,.24,gold),text(heading,heading,2.78,.13,.48,white,True),text(body,body,2.78,-.8,.30,muted)]
    objects[-1].data.space_line=1.35
    visibility(objects,start,end)
# Feature rings hover just clear of the selected face; they are visual annotations.
hi=emission('Feature halo • firefly',GOLD,3)
def ring(name,xy,radius,z,start,end):
    pts=[(xy[0]+radius*math.cos(a*math.tau/96),xy[1]+radius*math.sin(a*math.tau/96),z) for a in range(97)]
    o=line(name,pts,hi,.026,rig); visibility([o],start,end); return o
# Coordinates transformed from KiCad XY into centered Blender millimetres.
def xy(x,y):return (x-99.45,100-y)
ring('Highlight • touch',xy(97.6,100.15),.89,-.43,158,200)
for ref,x,y in [('D0',94.45,103.5),('D1',94.45,101.166667),('D2',94.45,98.833333),('D3',94.45,96.5),('D4',96.225,95),('VCC',98.225,95),('GND',96.225,105),('BAT',98.225,105)]:
    ring('Highlight • '+ref,xy(x,y),.83,-.43,201,263)
for x,y in [(95.9,103.73),(95.9,96.27)]:ring('Highlight • RGB',xy(x,y),1.02,1.15,318,352)
# Light a subtle core perimeter for the final reveal.
x,y=xy(98.175,98.42)
o=line('Highlight • processor',[(x-1.63,y-1.63,1.19),(x+1.63,y-1.63,1.19),(x+1.63,y+1.63,1.19),(x-1.63,y+1.63,1.19),(x-1.63,y-1.63,1.19)],hi,.023,rig);visibility([o],375,410)
# The small spark repeats the PCB mark, without adding geometry to the hardware.
for angle in [0,math.pi/4,math.pi/2,3*math.pi/4]:
    dx=.32*math.cos(angle);dy=.32*math.sin(angle)
    line('Brand spark',[(10.3-dx,3.8-dy,8),(10.3+dx,3.8+dy,8)],gold,.045)
scene.use_nodes=True; n=scene.node_tree.nodes; n.clear(); render=n.new('CompositorNodeRLayers'); glow=n.new('CompositorNodeGlare'); glow.glare_type='FOG_GLOW'; glow.quality='HIGH'; glow.threshold=2; glow.size=7
comp=n.new('CompositorNodeComposite'); scene.node_tree.links.new(render.outputs['Image'],glow.inputs['Image']);scene.node_tree.links.new(glow.outputs['Image'],comp.inputs[0])
scene.render.filepath='//../.build/blender/frames/frame_'; scene.frame_set(48)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.type='RENDERED'

bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'FireFLY-studio.blend'))
if '--preview' in sys.argv:
    scene.render.resolution_percentage=65
    for frame in [48,180,235,335,396]:
        scene.frame_set(frame); scene.render.filepath=str(ROOT/f'.build/blender/preview-{frame}.png');bpy.ops.render.render(write_still=True)
if '--render' in sys.argv:
    scene.render.filepath=str(FRAMES/'frame_'); bpy.ops.render.render(animation=True)
