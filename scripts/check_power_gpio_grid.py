"""Check the PG.4 castellated grid and refresh physical board summaries (KiCad Python)."""
from pathlib import Path
import json,os
import pcbnew as k,wx
from shapely.geometry import Polygon
from shapely.ops import unary_union
from power_gpio_pad_grid import POSITIONS
ROOT=Path(__file__).resolve().parents[1];REPORT=ROOT/'reports/castellated-power-gpio'
app=wx.AppConsole();b=k.LoadBoard(str(ROOT/'hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb'))
fs={f.GetReference():f for f in b.GetFootprints()};rows=[]
for ref,xy in POSITIONS.items():
 f=fs[ref];p=next(iter(f.Pads()));actual=tuple(map(k.ToMM,p.GetPosition()))
 assert all(abs(a-c)<1e-6 for a,c in zip(actual,xy)),(ref,actual,xy)
 ij=[(actual[0]-94.45)/2,(actual[1]-95)/2]
 assert all(abs(v-round(v))<1e-6 for v in ij),(ref,ij)
 for layer,size in [(k.F_Cu,1.1),(k.B_Cu,1.2)]:
  assert all(abs(k.ToMM(v)-size)<1e-6 for v in p.GetSize(layer))
 assert abs(k.ToMM(p.GetDrillSize().x)-.6)<1e-6
 rows.append(dict(reference=ref,net=p.GetNetname(),center_mm=actual,grid_index=[round(v) for v in ij]))
(REPORT/'pad-grid.json').write_text(json.dumps(dict(pitch_mm=2,origin_mm=[94.45,95],top_land_diameter_mm=1.1,bottom_land_diameter_mm=1.2,drill_mm=.6,pads=rows),indent=2)+'\n')
poly=k.SHAPE_POLY_SET();b.GetBoardPolygonOutlines(poly,False)
points=[poly.COutline(i).CPoint(j) for i in range(poly.OutlineCount()) for j in range(poly.COutline(i).PointCount())]
size=[k.ToMM(max(getattr(p,a) for p in points)-min(getattr(p,a) for p in points)) for a in ['x','y']]
assert all(abs(v-10)<1e-6 for v in size)
tracks=list(b.GetTracks());vias=[t for t in tracks if t.GetClass()=='PCB_VIA']
summary=dict(overall_mm=size,copper_layers=b.GetCopperLayerCount(),thickness_mm=k.ToMM(b.GetDesignSettings().GetBoardThickness()),track_segments=len(tracks)-len(vias),signal_vias=len(vias),via_dimensions_mm=sorted({(k.ToMM(t.GetWidth(k.F_Cu)),k.ToMM(t.GetDrillValue())) for t in vias}),measurement='Finished Edge.Cuts centerline outline, excluding drawing stroke width')
assert summary['copper_layers']==2 and summary['thickness_mm']==.8
assert summary['via_dimensions_mm']==[(.45,.25)]
(REPORT/'board-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
def shape(p):
 return unary_union([Polygon([(k.ToMM(p.COutline(i).CPoint(j).x),k.ToMM(p.COutline(i).CPoint(j).y)) for j in range(p.COutline(i).PointCount())]) for i in range(p.OutlineCount())])
env=json.loads((REPORT/'assembly-envelopes.json').read_text());r=json.loads((REPORT/'power-placement.json').read_text())
for ref,entry in r.items():
 body=unary_union([Polygon(ps) for ps in env[ref]])
 gap,pad=min((body.distance(shape(next(iter(fs[name].Pads())).GetEffectivePolygon(k.F_Cu))),name) for name in POSITIONS)
 entry['nearest_castellated_pad']=pad;entry['minimum_package_to_top_castellation_copper_mm']=round(gap,6)
(REPORT/'power-placement.json').write_text(json.dumps(r,indent=2)+'\n')
print('PASS: eight pads on shared 2 mm grid; 10 x 10 mm, two layers, 0.8 mm; rings and standard vias verified.',flush=True)
os._exit(0)
