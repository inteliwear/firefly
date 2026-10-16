from pathlib import Path
import pcbnew as k,wx,json,math,os,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent;P=ROOT/'hardware/variants/castellated-10x10';app=wx.AppConsole();b=k.LoadBoard(str(P/'FireFLY-castellated.kicad_pcb'));fs={f.GetReference():f for f in b.GetFootprints()};bad=[]
expected={'TP6':'D3','TP2':'D2','TP3':'D1','TP4':'D0','TP5':'D4','E1':'TOUCH_PB1','TP1':'VSYS','TP9':'GND','TP10':'BAT+'}
for ref,net in expected.items():assert all(p.GetNetname()==net for p in fs[ref].Pads())
u={p.GetNumber():p.GetNetname() for p in fs['U1'].Pads() if p.GetNumber()}
for pin,net in {'5':'D3','6':'LED2_IN','8':'D2','10':'D1','11':'TOUCH_PB1','12':'D0','13':'LED1_IN','4':'D4','17':'USB_DM','18':'USB_DP'}.items():assert u[pin]==net,(pin,u[pin],net)
assert b.GetCopperLayerCount()==2 and abs(k.ToMM(b.GetDesignSettings().GetBoardThickness())-.8)<1e-6
assert len([f for f in fs.values() if f.GetReference().startswith('TP')])==8
assert not any(p.IsOnLayer(k.B_Paste) for f in fs.values() for p in f.Pads())
for t in b.GetTracks():
 if t.GetClass()!='PCB_VIA':continue
 assert abs(k.ToMM(t.GetWidth(k.F_Cu))-.45)<1e-6 and abs(k.ToMM(t.GetDrillValue())-.25)<1e-6
 vx,vy=k.ToMM(t.GetPosition().x),k.ToMM(t.GetPosition().y);vr=k.ToMM(t.GetDrillValue())/2
 for f in fs.values():
  for p in f.Pads():
   if not p.IsOnLayer(k.F_Paste):continue
   x,y=k.ToMM(p.GetPosition().x),k.ToMM(p.GetPosition().y);w,h=k.ToMM(p.GetSize().x),k.ToMM(p.GetSize().y)
   if round(p.GetOrientationDegrees())%180==90:w,h=h,w
   if math.hypot(max(abs(vx-x)-w/2,0),max(abs(vy-y)-h/2,0))<vr:bad.append((t.GetNetname(),f.GetReference(),p.GetNumber()))
assert not bad,bad
p=next(iter(fs['E1'].Pads()));assert p.IsOnLayer(k.B_Cu) and not p.IsOnLayer(k.B_Mask) and not p.IsOnLayer(k.B_Paste)
assert abs(k.ToMM(p.GetSize().x)-1.5)<1e-6
root=ET.parse(ROOT/'reports/castellated-10x10/schematic-netlist.xml').getroot();schem={}
for net in root.find('nets'):
 for node in net.findall('node'):schem[node.attrib['ref'],node.attrib['pin']]=net.attrib['name'].lstrip('/')
for f in fs.values():
 for p in f.Pads():
  if not p.GetNumber():continue
  net=p.GetNetname();assert net,(f.GetReference(),p.GetNumber(),'no net')
  if net.startswith('NC_'):continue
  assert schem.get((f.GetReference(),p.GetNumber()))==net,(f.GetReference(),p.GetNumber(),net,schem.get((f.GetReference(),p.GetNumber())))
orig=k.LoadBoard(str(ROOT/'scripts/fixtures/connector-baseline.kicad_pcb'))
def pads(board):
 j=next(f for f in board.GetFootprints() if f.GetReference()=='J1')
 return sorted((p.GetNumber(),p.GetPosition().x,p.GetPosition().y,p.GetSize().x,p.GetSize().y,p.GetNetname(),p.GetLayerSet().FmtBin()) for p in j.Pads())
assert pads(orig)==pads(b),'USB contacts changed'

for f in fs.values():
 if not f.GetReference().startswith('TP'):continue
 p=list(f.Pads())[0]
 assert p.GetAttribute()==k.PAD_ATTRIB_PTH and p.GetProperty()==k.PAD_PROP_CASTELLATED
 assert abs(k.ToMM(p.GetDrillSize().x)-.6)<1e-6 and abs(k.ToMM(p.GetSize(k.F_Cu).x)-1.1)<1e-6
 assert abs(k.ToMM(p.GetSize(k.B_Cu).x)-1.4)<1e-6
 assert all(p.IsOnLayer(layer) for layer in [k.F_Cu,k.B_Cu,k.F_Mask,k.B_Mask])
 assert not p.IsOnLayer(k.F_Paste)
 x,y=k.ToMM(p.GetPosition().x),k.ToMM(p.GetPosition().y)
 assert min(abs(x-94.45),abs(y-95),abs(y-105))<1e-5
# Side contacts are mirrored across the body centerline, with matching 2 mm pitch.
for ref,position in {'TP5':(96.225,95), 'TP1':(98.225,95), 'TP9':(96.225,105), 'TP10':(98.225,105)}.items():
 p=fs[ref].GetPosition()
 assert all(abs(k.ToMM(v)-target)<1e-5 for v,target in zip(p,position)),(ref,position)
rear=[k.ToMM(fs[ref].GetPosition().y) for ref in ['TP6','TP2','TP3','TP4']]
assert abs(rear[0]+rear[3]-200)<1e-5 and abs(rear[1]+rear[2]-200)<1e-5
bb=b.GetBoardEdgesBoundingBox()
stroke=max(k.ToMM(d.GetWidth()) for d in b.GetDrawings() if d.GetLayer()==k.Edge_Cuts)
assert abs(k.ToMM(bb.GetWidth())-stroke-10)<.002 and abs(k.ToMM(bb.GetHeight())-stroke-10)<.002
print('PASS: 10 x 10 mm, two layers, 0.8 mm, eight castellations on three edges, symmetric 2 mm side pairs, 0.6 mm drills / 0.25 mm top and 0.40 mm bottom rings, top-only assembly, 0.45/0.25 vias, no drills in solder paste, matching schematic nets, unchanged USB contacts.',flush=True)
os._exit(0)
