"""Audit label-to-drill clearance and the reviewed label layout (run with KiCad Python)."""
import pcbnew as k,wx,os,json,hashlib
from pathlib import Path
from shapely.geometry import Point,Polygon
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb'
app=wx.AppConsole();b=k.LoadBoard(str(SOURCE))
def poly(ps):
 return unary_union([Polygon([(k.ToMM(ps.COutline(i).CPoint(j).x),k.ToMM(ps.COutline(i).CPoint(j).y)) for j in range(ps.COutline(i).PointCount())], [[(k.ToMM(ps.CHole(i,h).CPoint(j).x),k.ToMM(ps.CHole(i,h).CPoint(j).y)) for j in range(ps.CHole(i,h).PointCount())] for h in range(ps.HoleCount(i))]) for i in range(ps.OutlineCount())])
def shape(g):
 ps=k.SHAPE_POLY_SET();g.TransformShapeToPolygon(ps,g.GetLayer(),0,k.FromMM(.001),k.ERROR_OUTSIDE);return poly(ps)
vias=[v for v in b.GetTracks() if v.GetClass()=='PCB_VIA']
holes=unary_union([Point(k.ToMM(v.GetPosition().x),k.ToMM(v.GetPosition().y)).buffer(k.ToMM(v.GetDrillValue())/2,resolution=32) for v in vias])
labels={};rows=[];violations=[]
for g in b.GetDrawings():
 if g.GetLayer() not in (k.F_SilkS,k.B_SilkS):continue
 sh=shape(g)
 overlap=sh.intersection(holes).area/sh.area if sh.area else 0
 name=g.GetText() if g.GetClass()=='PCB_TEXT' else g.m_Uuid.AsString()
 row=dict(item=name,layer=k.LayerName(g.GetLayer()),drill_overlap_fraction=round(overlap,6),drill_clearance_mm=round(sh.distance(holes),6))
 rows.append(row)
 if g.GetClass()=='PCB_TEXT' and name in ('D0','D1','D2','D3','D4','VCC','BAT','GND'):
  bounds=sh.bounds;center=((bounds[0]+bounds[2])/2,(bounds[1]+bounds[3])/2)
  row.update(ink_center_mm=center,font_size_mm=[k.ToMM(g.GetTextSize().x),k.ToMM(g.GetTextSize().y)],stroke_mm=k.ToMM(g.GetTextThickness()))
  labels[name]=row
  if overlap>1e-8 or sh.distance(holes)<.05-1e-5:violations.append(name+': ink is too close to a via drill')
  if any(abs(a-c)>1e-5 for a,c in zip(row['font_size_mm'],(.36,.7))) or abs(row['stroke_mm']-.09)>1e-5:violations.append(name+': font mismatch')
# Side labels share a column; small offsets avoid drills in the fixed layout.
expected={'D0':(95.625,103),'D1':(95.625,101),'D2':(95.625,99.175),'D3':(95.625,97.6),'D4':(96.1,96.1),'VCC':(98.45,96.1),'GND':(96.375,103.925),'BAT':(98.2,103.925)}
for name,position in expected.items():
 if name not in labels or any(abs(a-c)>.002 for a,c in zip(labels[name]['ink_center_mm'],position)):violations.append(name+': alignment differs')
for name,g in [(g.GetText(),g) for g in b.GetDrawings() if g.GetClass()=='PCB_TEXT' and g.GetLayer() in (k.F_SilkS,k.B_SilkS)]:
 if shape(g).distance(holes)<.05-1e-5:violations.append(name+': text/drill clearance')
for name,g in [(g.GetText(),g) for g in b.GetDrawings() if g.GetClass()=='PCB_TEXT' and g.GetLayer()==k.B_SilkS]:
 for other in b.GetDrawings():
  if other.GetClass()=='PCB_TEXT' and other.GetLayer()==k.B_SilkS and other.GetText()!=name and shape(g).distance(shape(other))<.08:violations.append(name+': close to '+other.GetText())
report=dict(source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),method='Actual silkscreen ink polygons against via drill openings. Visual layout audit; not a fabrication tolerance or print-loss guarantee.',layout_note='Matching 0.70 mm pin labels, one side column and shared top/bottom rows. D3 is offset 0.60 mm vertically; other nudges are smaller. Vias remain fixed. The text remains smaller/thinner than the user-cited JLC legibility guideline.',minimum_text_drill_clearance_mm=.05,items=rows,violations=violations)
(ROOT/'reports/castellated-power-gpio/silkscreen-clearance.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'maximum_label_overlap_fraction':max(r['drill_overlap_fraction'] for r in labels.values()),'violations':violations}),flush=True)
os._exit(1 if violations else 0)
