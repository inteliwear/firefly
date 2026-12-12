import pcbnew as k,wx,os,json,math
from pathlib import Path
app=wx.AppConsole();root=Path(__file__).resolve().parents[1]
b=k.LoadBoard(str(root/'hardware/variants/castellated-power33/FireFLY-short-lip.kicad_pcb'))
a=k.LoadBoard(str(root/'hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb'))
j=next(f for f in b.GetFootprints() if f.GetReference()=='J1');oj=next(f for f in a.GetFootprints() if f.GetReference()=='J1')
old={p.GetNumber():p for p in oj.Pads()};rows=[]
for p in j.Pads():
 op=old[p.GetNumber()];x,y=k.ToMM(p.GetPosition().x),k.ToMM(p.GetPosition().y);w=k.ToMM(p.GetSize().x)
 ox=k.ToMM(op.GetPosition().x);ow=k.ToMM(op.GetSize().x)
 assert abs((x-w/2)-(ox-ow/2)-.55)<1e-6
 assert p.GetNetname()==op.GetNetname() and p.GetLayerSet().FmtBin()==op.GetLayerSet().FmtBin()
 assert p.GetPosition().y==op.GetPosition().y
 target=104.2 if p.GetNetname() in ('GND','VBUS') else 104.0
 assert abs(x+w/2-target)<1e-6,(p.GetNumber(),x+w/2)
 assert abs(w-(2.05 if p.GetNetname() in ('GND','VBUS') else 1.85))<1e-6
 rows.append({'pad':p.GetNumber(),'net':p.GetNetname(),'length_mm':round(w,3),'tip_x_mm':round(x+w/2,3)})
bb=b.GetBoardEdgesBoundingBox();stroke=max(k.ToMM(d.GetWidth()) for d in b.GetDrawings() if d.GetLayer()==k.Edge_Cuts)
assert abs(k.ToMM(bb.GetWidth())-stroke-10)<.002
assert abs(k.ToMM(bb.GetHeight())-stroke-10)<.002
for f in b.GetFootprints():
 if f.GetReference()!='J1':
  of=next(g for g in a.GetFootprints() if g.GetReference()==f.GetReference())
  assert f.GetPosition()==of.GetPosition() and f.GetOrientationDegrees()==of.GetOrientationDegrees()
r={'status':'PASS','overall_mm':[10,10],'body_width_mm':6.1,'body_width_gain_mm':.55,'body_area_gain_mm2':5.5,'tip_margin_mm':.25,'power_ground_ahead_of_data_mm':.2,'pads':rows,'limitation':'Mechanical prototype; physical cable fit and contact sequencing not validated. Power33 LDO layout is separate and unfinished.'}
(root/'reports/castellated-power33/short-lip-dimensions.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r,indent=2),flush=True);os._exit(0)
