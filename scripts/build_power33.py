"""Build the separately reviewable 3.3 V revision; never overwrite ordered files.

Run with KiCad Python. Routing is completed by route_power33.py afterwards.
"""
from pathlib import Path
import json, os, shutil
import pcbnew as k, wx
from shorten_usb_lip import make_space

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'hardware/variants/castellated-10x10'
OUT=ROOT/'hardware/variants/castellated-power33'
REPORT=ROOT/'reports/castellated-power33'
OUT.mkdir(exist_ok=True); REPORT.mkdir(exist_ok=True)
app=wx.AppConsole()
b=k.LoadBoard(str(SRC/'FireFLY-castellated.kicad_pcb'))
mechanical_retained=make_space(b)
fs={f.GetReference():f for f in b.GetFootprints()}
def pt(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def net(n):
    found=b.FindNet(n)
    if found:return found
    found=k.NETINFO_ITEM(b,n);b.Add(found);return found
def connect(f,pins):
    for p in f.Pads():
        if p.GetNumber() in pins:p.SetNet(net(pins[p.GetNumber()]))
def place(f,x,y,a=0):
    f.SetOrientationDegrees(a);f.SetPosition(pt(x,y))
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
def add(lib,name,ref,value,x,y,a,pins):
    f=k.FootprintLoad(str(lib),name);b.Add(f);f.SetReference(ref);f.SetValue(value)
    place(f,x,y,a);connect(f,pins);fs[ref]=f;return f

# Remove obsolete battery P-MOS and its gate pulldown.
removed=[fs.pop(ref) for ref in ['Q1','R4']]
for f in removed:b.Remove(f)
# Open the assembly gaps called out by JLCPCB.
place(fs['D2'],95.9,96.10,90)
place(fs['D1'],95.9,103.90,-90)
place(fs['SW1'],98.15,101.0,180)
place(fs['R1'],95.425,98.9,90)
place(fs['R2'],95.425,100.45,90)
place(fs['R3'],95.425,102.0,-90)

# Both Schottky cathodes feed the LDO input. BAT is never tied to VCC.
connect(fs['D3'],{'1':'PWR_IN','2':'VBUS'})
add(ROOT/'hardware/Tiny.pretty','D3','D4','B5819WT C7502714',98.79,96.75,0,{'1':'PWR_IN','2':'BAT+'})
u=add(Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Package_TO_SOT_SMD.pretty'),
      'SOT-353_SC-70-5','U2','DS8561-33C5',98.3,103.35,0,
      {'1':'PWR_IN','2':'GND','3':'PWR_IN','4':'NC_U2','5':'VSYS'})
u.SetFPIDAsString('Package_TO_SOT_SMD:SOT-353_SC-70-5')
# 4.7 uF nominal leaves capacitance margin over the LDO's 1 uF minimum.
place(fs['C2'],98.95,102.15,0);fs['C2'].SetValue('4.7uF 10V X5R C23733')
add(ROOT/'hardware/Tiny.pretty','C2','C3','4.7uF 10V X5R C23733',97.4,102.15,0,{'1':'PWR_IN','2':'GND'})

# Preserve all signal copper initially; rebuild power copper and affected routes.
tracks=list(b.GetTracks())
for t in tracks:
    if t.GetNetname() in ['VBUS','VSYS','BAT+']:b.Remove(t)
zones=list(b.Zones())
for z in zones:
    if not z.GetIsRuleArea():z.UnFill()

title=b.GetTitleBlock();title.SetTitle('FireFLY - 3.3 V power revision');title.SetRevision('P33 prototype');b.SetTitleBlock(title)
k.SaveBoard(str(OUT/'FireFLY-power33.kicad_pcb'),b)
shutil.copy2(SRC/'FireFLY-castellated.kicad_pro',OUT/'FireFLY-power33.kicad_pro')
for name in ['fp-lib-table','sym-lib-table']:
    shutil.copy2(SRC/name,OUT/name)
shutil.copytree(SRC/'FireFLY.pretty',OUT/'FireFLY.pretty',dirs_exist_ok=True)
print('Created separate 3.3 V PCB revision',flush=True)
os._exit(0)
