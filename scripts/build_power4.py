"""Build FireFLY's user-selected 4 V LDO + KY6801 variable-VCC prototype.
Run with KiCad Python. Does not modify the ordered hardware or fabrication files.
"""
from pathlib import Path
import json,os,shutil
import pcbnew as k,wx
from shorten_usb_lip import make_space
ROOT=Path(__file__).resolve().parents[1];SRC=ROOT/'hardware/variants/castellated-10x10';OUT=ROOT/'hardware/variants/castellated-power4';OUT.mkdir(exist_ok=True)
app=wx.AppConsole();b=k.LoadBoard(str(SRC/'FireFLY-castellated.kicad_pcb'));retained=make_space(b)
fs={f.GetReference():f for f in b.GetFootprints()}
def pt(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def net(n):
 r=b.FindNet(n)
 if r:return r
 r=k.NETINFO_ITEM(b,n);b.Add(r);return r
def pins(f,pinmap):
 for p in f.Pads():
  if p.GetNumber() in pinmap:p.SetNet(net(pinmap[p.GetNumber()]))
def place(f,x,y,a):
 f.SetOrientationDegrees(a);f.SetPosition(pt(x,y));f.Reference().SetVisible(False);f.Value().SetVisible(False)
def add(lib,name,ref,value,x,y,a,pinmap):
 f=k.FootprintLoad(str(lib),name);b.Add(f);f.SetReference(ref);f.SetValue(value);f.SetFPIDAsString(('Package_TO_SOT_SMD:' if 'Package_TO_SOT' in str(lib) else 'Tiny:')+name);place(f,x,y,a);pins(f,pinmap);fs[ref]=f;return f
removed=[fs.pop(ref) for ref in ['Q1','D3','C1','C2']];retained+=removed
for f in removed:b.Remove(f)
lib=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Package_TO_SOT_SMD.pretty')
# Q1A OFF, G=S: its body diode supplies VSYS from the regulated USB rail.
# Q1B: reverse-connected battery switch, controlled by the regulated USB rail.
q=add(lib,'SOT-23-6','Q1','KY6801',98.55,103.1,0,{'1':'VSYS','2':'VSYS','3':'USB_4V','4':'BAT+','5':'VSYS','6':'USB_4V'})
u=add(lib,'SOT-23','U2','SL73AL40SA',98.55,96.65,0,{'1':'GND','2':'USB_4V','3':'VBUS'})
# Compact reflow lands: 0.9 x 0.6 mm at +/-1.15 mm.
# 0.125 mm toe beyond the specified 2.95 mm maximum lead span.
for f in [q,u]:
 for p in f.Pads():
  local=p.GetPosition()-f.GetPosition()
  spacing=1.15 if f==q else 1.0
  local.x=k.FromMM(-spacing if local.x<0 else spacing)
  p.SetPosition(f.GetPosition()+local);p.SetSize(pt(.9 if f==q else .8,.6))
 f.SetFPIDAsString('FireFLY:'+('SOT-23-6-compact' if f==q else 'SOT-23-compact'))
place(fs['U1'],98.55,99.85,-90)
place(fs['SW1'],95.75,100.7,90)
place(fs['D2'],95.72,96.27,90);place(fs['D1'],95.72,103.73,-90)
cf=add(ROOT/'hardware/Tiny.pretty','C2','C1','1uF 25V C52923',95.8,97.65,0,{'1':'VSYS','2':'GND'});cf.SetPath(next(f.GetPath() for f in removed if f.GetReference()=='C1'))
place(fs['R1'],95.8,98.45,0);place(fs['R2'],96.8,100.0,90)
place(fs['R3'],96.8,101.5,90);place(fs['R4'],97.0,96.0,90);fs['R4'].SetValue('10k')
pins(fs['R4'],{'1':'USB_4V','2':'GND'})
add(ROOT/'hardware/Tiny.pretty','C2','C3','1uF 25V C52923',99.3,95.5,0,{'1':'VBUS','2':'GND'})
add(ROOT/'hardware/Tiny.pretty','C2','C4','4.7uF 10V C23733',97.2,97.8,0,{'1':'USB_4V','2':'GND'})
placement_path=OUT/'placement.json'
if placement_path.exists():
 for ref,(x,y,a) in json.loads(placement_path.read_text()).items():
  if ref in fs:place(fs[ref],x,y,a)
# Compact output-capacitor lands keep two MCU exits open. The exposed-pad
# stencil retains 51% paste coverage and a 0.28 mm central cross gap.
for f in [fs['C1'],fs['C3'],fs['C4']]:
 f.Models().clear();md=k.FP_3DMODEL();md.m_Filename='${KICAD10_3DMODEL_DIR}/Capacitor_SMD.3dshapes/C_0402_1005Metric.step';f.Add3DModel(md)
for p in fs['C4'].Pads():
 p.SetPosition(fs['C4'].GetPosition()+pt(.48 if p.GetNumber()=='1' else -.48,0));p.SetSize(pt(.4,.5))
for p in fs['U1'].Pads():
 if not p.GetNumber() and p.IsOnLayer(k.F_Paste):p.SetSize(pt(.68,.68))
for ref in ['C4','U1']:fs[ref].SetFPIDAsString('FireFLY:P4_'+ref)
map_path=OUT/'power4-symbols.json'
if map_path.exists():
 sm=json.loads(map_path.read_text())
 for ref in ['U2','Q1','C3','C4','R4']:
  fs[ref].SetPath(k.KIID_PATH('/'+sm['sheet']+'/'+sm['symbols'][ref]))
# All device moves require routing; preserve only the tongue-side USB fanout.
tracks=list(b.GetTracks());retained+=tracks
for t in tracks:
 coords=[t.GetPosition()] if t.GetClass()=='PCB_VIA' else [t.GetStart(),t.GetEnd()]
 if min(k.ToMM(p.x) for p in coords)<101.8:b.Remove(t)
for z in b.Zones():
 if not z.GetIsRuleArea():z.UnFill()
t=b.GetTitleBlock();t.SetTitle('FireFLY - 4 V LDO + KY6801 / variable VCC');t.SetRevision('P4 - UNROUTED PROTOTYPE');b.SetTitleBlock(t)
shutil.copytree(SRC/'FireFLY.pretty',OUT/'FireFLY.pretty',dirs_exist_ok=True)
shutil.copy2(ROOT/'hardware/variants/castellated-power33/FireFLY.pretty/USB-C-GND-VBUS-equal.kicad_mod',OUT/'FireFLY.pretty/USB-C-GND-VBUS-equal.kicad_mod')
# No component body silk in this dense area; assembly outlines remain on F.Fab.
for f in [q,u]:
 for g in list(f.GraphicalItems()):
  if g.GetLayer()==k.F_SilkS:retained.append(g);f.Remove(g)
for f,n in [(q,'SOT-23-6-compact'),(u,'SOT-23-compact'),(fs['C4'],'P4_C4'),(fs['U1'],'P4_U1')]:
 copy=k.FOOTPRINT(f);copy.SetReference('REF**');copy.SetValue(n);copy.SetPosition(pt(0,0));copy.SetOrientationDegrees(0);k.FootprintSave(str(OUT/'FireFLY.pretty'),copy)
shutil.copy2(SRC/'fp-lib-table',OUT/'fp-lib-table')
shutil.copy2(SRC/'FireFLY-castellated.kicad_pro',OUT/'FireFLY-power4.kicad_pro')
k.SaveBoard(str(OUT/'FireFLY-power4.kicad_pcb'),b)
print('Saved 4 V / KY6801 board draft',flush=True);os._exit(0)
