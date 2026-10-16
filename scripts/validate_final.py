from pathlib import Path
import pcbnew as k,wx,json,math,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent;P=ROOT/'hardware';app=wx.App(False);b=k.LoadBoard(str(P/'FireFLY.kicad_pcb'));fs={f.GetReference():f for f in b.GetFootprints()};bad=[]
expected={'TP6':'D0','TP2':'D1','TP3':'D2','TP4':'D3','TP5':'D4','E1':'TOUCH_PB1','TP1':'VSYS','TP9':'GND','TP10':'BAT+'}
for ref,net in expected.items():assert all(p.GetNetname()==net for p in fs[ref].Pads())
u={p.GetNumber():p.GetNetname() for p in fs['U1'].Pads() if p.GetNumber()}
for pin,net in {'5':'D0','6':'LED2_IN','8':'D1','10':'D2','11':'TOUCH_PB1','12':'D3','13':'LED1_IN','16':'D4','17':'USB_DM','18':'USB_DP'}.items():assert u[pin]==net,(pin,u[pin],net)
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
root=ET.parse(ROOT/'reports/schematic-netlist.xml').getroot();schem={}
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
def edges(board):
 result=[]
 for d in board.GetDrawings():
  if d.GetLayer()!=k.Edge_Cuts:continue
  mid=d.GetArcMid() if d.GetShape()==k.SHAPE_T_ARC else k.VECTOR2I(0,0)
  result.append([int(d.GetShape()),d.GetStart().x,d.GetStart().y,d.GetEnd().x,d.GetEnd().y,mid.x,mid.y])
 return sorted(result)
# The contact fixture remains historical; the outline was separately rounded
# at the user's request without changing the contact positions or dimensions.
approved=json.loads((ROOT/'scripts/fixtures/rounded-outline.json').read_text())
assert edges(b)==approved['edges_nm'],'Outline differs from approved rounded revision'
print('PASS: two layers, 0.8 mm, eight bottom pads, top-only assembly, 0.45/0.25 vias, no drills in solder paste, masked 1.5 mm touch electrode, matching schematic/PCB nets, approved rounded outline and unchanged USB contacts.')
