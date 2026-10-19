"""Report top copper land gaps independently of assembled component envelopes."""
import json,os
from pathlib import Path
import pcbnew as k,wx
from shapely.geometry import Polygon
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[1]
app=wx.AppConsole();b=k.LoadBoard(str(ROOT/'hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb'));pads=[]
for f in b.GetFootprints():
 if f.GetReference() in ['E1','J1'] or f.GetReference().startswith('TP'):continue
 for p in f.Pads():
  if not p.IsOnLayer(k.F_Cu):continue
  poly=p.GetEffectivePolygon(k.F_Cu);sh=[]
  for n in range(poly.OutlineCount()):
   chain=poly.COutline(n);sh.append(Polygon([(k.ToMM(chain.CPoint(j).x),k.ToMM(chain.CPoint(j).y)) for j in range(chain.PointCount())]))
  pads.append((f.GetReference(),p.GetNumber(),p.GetNetname(),unary_union(sh)))
pairs=[]
for i,(ref,num,net,shape) in enumerate(pads):
 for ref2,num2,net2,shape2 in pads[:i]:
  gap=shape.distance(shape2)
  if gap<.25:
   pairs.append({'pads':[ref+'.'+num,ref2+'.'+num2],'nets':[net,net2],'same_net':net==net2,'same_component':ref==ref2,'gap_mm':round(gap,6)})
pairs.sort(key=lambda p:p['gap_mm'])
r={'method':'Top copper pad polygons; excludes USB edge contacts, external castellations and touch electrode. Includes same-component and same-net pairs; independent from package spacing. Polygon approximation may differ slightly from native DRC.','different_net_threshold_mm':.15,'pairs_below_0_25_mm':pairs,'different_net_pairs_below_0_15_mm':[p for p in pairs if not p['same_net'] and p['gap_mm']<.14999]}
(ROOT/'reports/castellated-power-gpio/pad-spacing.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True);os._exit(0)
