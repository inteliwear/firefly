"""Audit accepted silk clipping and label alignment (run with KiCad Python)."""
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
 row=dict(item=name,layer=k.LayerName(g.GetLayer()),drill_overlap_fraction=round(overlap,6))
 rows.append(row)
 if g.GetClass()=='PCB_TEXT' and name in ('D0','D1','D2','D3','D4','VCC','BAT','GND'):
  bounds=sh.bounds;center=((bounds[0]+bounds[2])/2,(bounds[1]+bounds[3])/2)
  row.update(ink_center_mm=center,font_size_mm=[k.ToMM(g.GetTextSize().x),k.ToMM(g.GetTextSize().y)],stroke_mm=k.ToMM(g.GetTextThickness()))
  labels[name]=row
  if overlap>.06:violations.append(name+': more than 6% of ink overlaps a via drill')
  if any(abs(a-c)>1e-5 for a,c in zip(row['font_size_mm'],(.36,.7))) or abs(row['stroke_mm']-.09)>1e-5:violations.append(name+': font mismatch')
# Ink centers align with pad centers; the side labels share one column.
expected={'D0':(95.81,103),'D1':(95.81,101),'D2':(95.81,99),'D3':(95.81,97),'D4':(96.45,96.04),'VCC':(98.45,96.04),'GND':(96.45,103.98),'BAT':(98.45,103.98)}
for name,position in expected.items():
 if name not in labels or any(abs(a-c)>.002 for a,c in zip(labels[name]['ink_center_mm'],position)):violations.append(name+': alignment differs')
report=dict(source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),method='Actual silkscreen ink polygons against via drill openings. Visual layout audit; not a fabrication tolerance or print-loss guarantee.',accepted_compromise='Matching 0.70 mm tall pin labels aligned near pads; minor via clipping accepted by user. Vias remain fixed.',maximum_pin_label_ink_overlap_fraction=.06,items=rows,violations=violations)
(ROOT/'reports/castellated-power-gpio/silkscreen-clearance.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'maximum_label_overlap_fraction':max(r['drill_overlap_fraction'] for r in labels.values()),'violations':violations}),flush=True)
os._exit(1 if violations else 0)
