"""Audit package and lead envelopes independently of KiCad courtyard settings."""
import json,math,os
from pathlib import Path
import pcbnew as k,wx
from shapely.geometry import box,Point,Polygon
from shapely.affinity import rotate,translate
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/castellated-power4';OUT.mkdir(exist_ok=True)
app=wx.AppConsole();b=k.LoadBoard(str(ROOT/'hardware/variants/castellated-power4/FireFLY-power4.kicad_pcb'))
phys={};pads=[];holes=[]
for f in b.GetFootprints():
 r=f.GetReference();x,y=map(k.ToMM,f.GetPosition());ang=-f.GetOrientationDegrees()
 if r in ['J1','E1']:continue
 if r.startswith('TP'):
  holes.append((r,Point(x,y).buffer(.3,resolution=64)));continue
 dims={'U1':(3.1,3.1),'Q1':(1.7,3.02),'U2':(1.4,3.0),'SW1':(2.6,1.7),'D1':(1.4,1.4),'D2':(1.4,1.4)}
 w,h=dims.get(r,(1.05,.55));sh=[box(-w/2,-h/2,w/2,h/2)]
 if r=='Q1':
  for yy in [-.95,0,.95]:
   sh.extend([box(-1.475,yy-.25,-.85,yy+.25),box(.85,yy-.25,1.475,yy+.25)])
 if r=='U2':
  sh.extend([box(-1.275,yy-.25,-.7,yy+.25) for yy in [-.95,.95]])
  sh.append(box(.7,-.25,1.275,.25))
 if r=='SW1':
  for yy in [-.375,.375]:sh.extend([box(-1.5,yy-.30,-1.3,yy+.30),box(1.3,yy-.30,1.5,yy+.30)])
 phys[r]=translate(rotate(unary_union(sh),ang,origin=(0,0)),x,y)
pairs=sorted([{'parts':[a,c],'gap_mm':round(p.distance(phys[c]),6)} for i,(a,p) in enumerate(phys.items()) for c in list(phys)[:i]],key=lambda z:z['gap_mm'])
drills=sorted([{'part':a,'hole':r,'gap_mm':round(p.distance(h),6)} for a,p in phys.items() for r,h in holes],key=lambda z:z['gap_mm'])
report={'method':'Maximum specified MCU, switch, SOT package envelopes; conservative 1.05 x 0.55 mm passives and 1.4 x 1.4 mm LEDs; includes SOT and switch leads. Nominal placement; placement accuracy not included.','minimum_component_gap_mm':.2,'pairs':pairs,'violations':[z for z in pairs if z['gap_mm']<.2-1e-6],'drill_clearance':drills,'drill_violations':[z for z in drills if z['gap_mm']<.1-1e-6]}
(OUT/'assembly-spacing.json').write_text(json.dumps(report,indent=2));print(json.dumps({'closest':pairs[:8],'violations':report['violations'],'drill_violations':report['drill_violations']}),flush=True)
# Save physical outlines for a visual review.
(OUT/'assembly-envelopes.json').write_text(json.dumps({r:[list(p.exterior.coords)] if p.geom_type=='Polygon' else [list(q.exterior.coords) for q in p.geoms] for r,p in phys.items()}))
os._exit(0)
