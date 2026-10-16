"""Restore precise corner arcs, portable models and assembly files after KiKit."""
from pathlib import Path
import pcbnew as k, wx, math, csv, io, re, argparse
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--size',type=int,choices=[2,3,4],default=3)
args=parser.parse_args()
PANEL=f'{args.size}x{args.size}'
BOARD_COUNT=args.size**2
OUT=ROOT/f'manufacturing/jlcpcb/panel-{PANEL}'
app=wx.App(False)
p=OUT/f'FireFLY-panel-{PANEL}.kicad_pcb'
b=k.LoadBoard(str(p))
source=k.LoadBoard(str(ROOT/'hardware/FireFLY.kicad_pcb'))
u=next(f for f in source.GetFootprints() if f.GetReference()=='U1').GetPosition()
translations=[]
for f in b.GetFootprints():
 if re.fullmatch(r'B\d+_U1',f.GetReference()):
  translations.append((k.ToMM(f.GetPosition().x-u.x),k.ToMM(f.GetPosition().y-u.y)))
assert len(translations)==BOARD_COUNT
# KiKit approximates partial corner arcs at the tab junctions. Restore the
# original circles and snap adjoining tab segments to their exact endpoints.
shapes=[d for d in b.GetDrawings() if d.GetLayer()==k.Edge_Cuts]
snaps={}; count=0
for dx,dy in translations:
 for cx,cy in [(95.55,95.85),(99.4,95.85),(99.4,104.15),(95.55,104.15)]:
  cx+=dx;cy+=dy
  for d in shapes:
   if d.GetShape() not in [k.SHAPE_T_SEGMENT,k.SHAPE_T_ARC]:continue
   pts=[d.GetStart(),d.GetEnd()]
   xy=[(k.ToMM(v.x),k.ToMM(v.y)) for v in pts]
   if not all(abs(math.hypot(x-cx,y-cy)-.6)<.003 for x,y in xy):continue
   angles=[math.atan2(y-cy,x-cx) for x,y in xy]
   for i,(x,y) in enumerate(xy):
    for angle in [0,math.pi/2,math.pi,3*math.pi/2]:
     if math.hypot(x-cx-.6*math.cos(angle),y-cy-.6*math.sin(angle))<.04:angles[i]=angle
   delta=(angles[1]-angles[0]+math.pi)%(2*math.pi)-math.pi
   if abs(delta)>math.pi/2+.01:continue
   def point(a):return k.VECTOR2I(k.FromMM(cx+.6*math.cos(a)),k.FromMM(cy+.6*math.sin(a)))
   a,c=point(angles[0]),point(angles[1]);mid=point(angles[0]+delta/2)
   for old,new in zip(pts,[a,c]):snaps[(old.x,old.y)]=new
   d.SetShape(k.SHAPE_T_ARC);d.SetArcGeometry(a,mid,c);count+=1
for d in shapes:
 if d.GetShape()!=k.SHAPE_T_SEGMENT:continue
 for get,setter in [(d.GetStart,d.SetStart),(d.GetEnd,d.SetEnd)]:
  q=get()
  if (q.x,q.y) in snaps:setter(snaps[(q.x,q.y)])
# Use five equally spaced holes across each 3.2 mm tab. The outer hole
# centers meet the routed tab sides; each 0.5 mm hole is tangent to the
# finished board edge (row offset = drill radius = 0.25 mm).
mousebites=[f for f in b.GetFootprints() if f.GetReference().startswith('KiKit_MB_')]
assert mousebites
prototype=k.FOOTPRINT(mousebites[0])
for f in mousebites:b.Remove(f)
for board_index,(dx,dy) in enumerate(sorted(translations,key=lambda p:(p[1],p[0]))):
 for side,y in enumerate([95.0+dy,105.0+dy]):
  for hole in range(5):
   f=k.Cast_to_FOOTPRINT(prototype.Duplicate(False))
   f.SetReference(f'KiKit_MB_{board_index*2+side+1}_{hole+1}')
   f.SetPosition(k.VECTOR2I(k.FromMM(95.875+dx+0.8*hole),k.FromMM(y)))
   b.Add(f)
assert sum(f.GetReference().startswith('KiKit_MB_') for f in b.GetFootprints())==BOARD_COUNT*10
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b)
# Model wrappers returned by Models() are copies in this KiCad build.
# Rewrite the saved paths so a fresh panel rebuild retains its 3D assembly.
p.write_text(p.read_text().replace('${KIPRJMOD}/models/',
    '${KIPRJMOD}/../../../hardware/models/'))
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Tiny") (type "KiCad") (uri "${KIPRJMOD}/../../../hardware/Tiny.pretty") (options "") (descr "FireFLY footprints")))\n')
base=list(csv.DictReader(io.StringIO((ROOT/'manufacturing/jlcpcb/FireFLY-CPL.csv').read_text())))
placements={row['Designator']:row for row in base};result=[]
# C6488156 has a 180-degree JLC library offset from Tiny:Q1.
# KiCad Q1 = 180 degrees; JLC CPL Q1 = 0 degrees (two leads at +X).
assert placements['Q1']['Rotation']=='0', 'Q1 requires the JLC-specific rotation correction'
for f in b.GetFootprints():
 m=re.fullmatch(r'B(\d+)_(.+)',f.GetReference())
 if not m or m[2] not in placements:continue
 row=dict(placements[m[2]]);row['Designator']=f.GetReference();row['Mid X']=f'{k.ToMM(f.GetPosition().x):.6f}'.rstrip('0').rstrip('.');row['Mid Y']=f'{-k.ToMM(f.GetPosition().y):.6f}'.rstrip('0').rstrip('.');result.append(row)
assert len(result)==BOARD_COUNT*len(base)
result.sort(key=lambda row:(int(row['Designator'].split('_')[0][1:]),row['Designator']))
with (OUT/f'FireFLY-panel-{PANEL}-CPL.csv').open('w',newline='') as out:
 w=csv.DictWriter(out,fieldnames=list(base[0]),quoting=csv.QUOTE_ALL);w.writeheader();w.writerows(result)
bom=list(csv.DictReader(io.StringIO((ROOT/'manufacturing/jlcpcb/FireFLY-BOM.csv').read_text())))
for row in bom:row['Designator']=','.join(f'B{i}_{ref}' for i in range(BOARD_COUNT) for ref in row['Designator'].split(','))
assert sum(len(row['Designator'].split(',')) for row in bom)==len(result)
with (OUT/f'FireFLY-panel-{PANEL}-BOM.csv').open('w',newline='') as out:
 w=csv.DictWriter(out,fieldnames=list(bom[0]),quoting=csv.QUOTE_ALL);w.writeheader();w.writerows(bom)
print(f'Restored {count} corner arc segments; {BOARD_COUNT} boards / {len(result)} top-side placements.')
