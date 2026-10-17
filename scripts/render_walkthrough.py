#!/usr/bin/env python3
"""Build the detailed Blender tour, render chapter plates and two short flips."""
from pathlib import Path
import bpy,json,math,sys
ROOT=Path(__file__).resolve().parents[1]; BUILD=ROOT/'.build/walkthrough'; OUT=ROOT/'renders'
chapters=json.loads((BUILD/'timing.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(OUT/'FireFLY-studio.blend'))
s=bpy.context.scene
for o in list(bpy.data.objects):
    if o.type in ('FONT','CURVE'):bpy.data.objects.remove(o,do_unlink=True)
s.timeline_markers.clear();s.animation_data_clear()
rig=bpy.data.objects['Board • animated assembly'];rig.animation_data_clear()
s.frame_start=1;s.frame_end=chapters[-1]['end'];s.render.fps=24
s.eevee.taa_render_samples=48
s.render.resolution_percentage=100
white=bpy.data.materials['Ivory typography'];muted=bpy.data.materials['Sage typography'];gold=bpy.data.materials['Firefly yellow']
hi=gold.copy();hi.name='Walkthrough highlights'
for node in hi.node_tree.nodes:
    if node.type=='EMISSION':node.inputs[1].default_value=3
font=bpy.data.fonts['Arial Regular'];bold=bpy.data.fonts['Arial Bold']
def text(name,body,x,y,size,mat=white,heavy=False):
    c=bpy.data.curves.new(name,'FONT');c.body=body;c.font=bold if heavy else font;c.size=size;c.space_character=1.03;c.space_line=1.42
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);o.location=(x,y,8);c.materials.append(mat);return o
def line(name,pts,mat=gold,width=.023,parent=None):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=width;c.bevel_resolution=3
    sp=c.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,v in zip(sp.points,pts):p.co=(*v,1)
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);o.parent=parent;c.materials.append(mat);return o
def visible(objects,start,end):
    for o in objects:
        for f,v in [(0,True),(start,False),(end+1,True)]:
            o.hide_render=v;o.hide_viewport=v;o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)
def xy(x,y):return x-99.45,100-y
parts={'U1':(98.175,98.42,1.65,1.2),'D1':(95.9,103.73,1.0,1.15),'D2':(95.9,96.27,1.0,1.15),'SW1':(98.15,101,1.48,1.05),'R1':(97.2,102.155,.69,.87),'R2':(98.75,102.155,.69,.87),'R3':(95.425,102,.69,.87),'R4':(95.425,98.9,.69,.87),'C1':(95.45,97.5,.72,1.02),'C2':(95.425,100.45,.72,1.02),'Q1':(98.22,103.505,1.36,1.57),'D3':(98.79,95.93,.93,1.1),'E1':(97.6,100.15,.89,-.43)}
for ref,x,y in [('D0',94.45,103.5),('D1',94.45,101.166667),('D2',94.45,98.833333),('D3',94.45,96.5),('D4',96.225,95),('VCC',98.225,95),('GND',96.225,105),('BAT',98.225,105)]:parts[ref+'pad']=(x,y,.8,-.43)
def highlight(ref):
    if ref=='J1':
        pts=[(*xy(x,y),.45) for x,y in [(100.1,96.4),(104.3,96.4),(104.3,103.6),(100.1,103.6),(100.1,96.4)]]
    else:
        x,y,r,z=parts[ref];x,y=xy(x,y)
        if ref=='U1':pts=[(x-r,y-r,z),(x+r,y-r,z),(x+r,y+r,z),(x-r,y+r,z),(x-r,y-r,z)]
        else:pts=[(x+r*math.cos(i*math.tau/96),y+r*math.sin(i*math.tau/96),z) for i in range(97)]
    return line('Spotlight '+ref,pts,hi,.026,rig)
text('Series','F I R E F L Y   /   A   G U I D E D   T O U R',-11.4,6.15,.18,muted)
text('Wordmark','FireFLY',2.65,-5.65,.45,white,True)
text('Edition','CASTELLATED EDITION  /  OCT 2026',5.0,-5.55,.17,muted)
line('Rule',[(2.65,2.3,8),(11.2,2.3,8)],muted,.008)
editor=s.sequence_editor_create()
# Clear old sound strips if rebuilding from an edited base.
for strip in list(editor.strips):editor.strips.remove(strip)
for c in chapters:
    i=c['index'];start,end=c['start'],c['end'];s.timeline_markers.new(f"{i:02} / {c['title']}",frame=start)
    pose=(9,-12,-7) if c['side']=='top' else (7,168,7)
    for frame in [start,end]:
        rig.rotation_euler=[math.radians(a) for a in pose];rig.keyframe_insert('rotation_euler',frame=frame)
    objs=[text(f'Chapter {i}',f"{i:02} / 14   —   {c['tag']}",2.65,4.85,.22,gold),text('Heading',c['title'],2.65,3.65,.63,white,True),text('Specification',c['spec'],2.65,2.7,.25,gold),text('Explanation',c['body'],2.65,1.45,.34),text('Note',c['note'],2.65,-3.05,.265,muted),text('Face',c['side'].upper()+' VIEW',-9.5,-5.6,.20,gold)]
    objs += [highlight(f) for f in c['features']]
    visible(objs,start,end)
    editor.strips.new_sound(f"{i:02} narration",c['audio'],channel=1,frame_start=start+8)
# Two actual 3D flips between the held chapter compositions.
for index,title in [(8,'Turn to the underside'),(12,'Back to the top')]:
    prev=chapters[index-1];nxt=chapters[index];start=prev['end']+1;end=nxt['start']-1
    s.timeline_markers.new(title,frame=start)
    objs=[text(title,title,2.65,3.65,.63,white,True),text('Turning','THE OTHER SIDE OF FIREFLY',2.65,4.85,.22,gold)]
    visible(objs,start,end)
# Prevent angular overshoot on the two transitions.
for fc in rig.animation_data.action.fcurves:
    for key in fc.keyframe_points:key.handle_left_type='AUTO_CLAMPED';key.handle_right_type='AUTO_CLAMPED'
s.frame_set(40);s.render.filepath='//../.build/walkthrough/frame_'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'FireFLY-walkthrough.blend'))
# Camera-space bounds of every card: all copy must fit the right-hand column.
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type=='FONT' and o.location.x>2:
        assert o.location.x+o.dimensions.x <12.0,(o.name,o.dimensions.x)
if '--plates' in sys.argv:
    for c in chapters:
        only=next((int(a.split('=')[1]) for a in sys.argv if a.startswith('--only=')),None)
        if only and c['index']!=only:continue
        s.frame_set(c['start']+20);s.render.filepath=str(BUILD/f"plate-{c['index']:02}.png");bpy.ops.render.render(write_still=True)
if '--flips' in sys.argv:
    s.eevee.taa_render_samples=24
    for index in [8,12]:
        for frame in range(chapters[index-1]['end']+1,chapters[index]['start']):
            s.frame_set(frame);s.render.filepath=str(BUILD/f'flip-{index:02}-{frame:05}.png');bpy.ops.render.render(write_still=True)
print('WALKTHROUGH SCENE READY',flush=True)
