"""Build the GPIO power revision from the committed ordered revision.
Run with KiCad Python. The source board is preserved by Git and this variant.
"""
from pathlib import Path
import json,os,shutil
import pcbnew as k,wx
from shorten_usb_lip import make_space
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'hardware/variants/castellated-10x10'; OUT=ROOT/'hardware/variants/castellated-power-gpio'
app=wx.AppConsole(); b=k.LoadBoard(str(SRC/'FireFLY-castellated.kicad_pcb')); retained=make_space(b,OUT/'FireFLY.pretty')
fs={f.GetReference():f for f in b.GetFootprints()}
def pt(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def net(n):
 r=b.FindNet(n)
 if r:return r
 r=k.NETINFO_ITEM(b,n);b.Add(r);return r
def pins(f,pm):
 for p in f.Pads():
  if p.GetNumber() in pm:p.SetNet(net(pm[p.GetNumber()]))
def place(f,x,y,a):
 f.SetOrientationDegrees(a);f.SetPosition(pt(x,y));f.Reference().SetVisible(False);f.Value().SetVisible(False)
for ref in ['C1','C2','D3','Q1']:
 f=fs.pop(ref);retained.append(f);b.Remove(f)
lib=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')
def add(libdir,name,ref,value,pos,pm,prefix):
 f=k.FootprintLoad(str(libdir),name);b.Add(f);f.SetReference(ref);f.SetValue(value);f.SetFPIDAsString(prefix+':'+name);place(f,*pos);pins(f,pm);fs[ref]=f
 for g in list(f.GraphicalItems()):
  if g.GetLayer()==k.F_SilkS:retained.append(g);f.Remove(g)
 return f
for ref,pos in {'U1':(96.79,100.2298,-90),'SW1':(99.65,101.4488,-90.0),'D1':(95.72,103.73,-90),'D2':(95.72,96.27,90),'R1':(100.225,98.9988,-90.0),'R2':(99.1299,98.935,0.0),'R3':(100.1,97.4362,-90.0)}.items():place(fs[ref],*pos)
add(ROOT/'hardware/Tiny.pretty','C2','C1','1uF 25V C52923',(95.5,97.745,0.0),{'1':'VSYS','2':'GND'},'Tiny')
fs['C1'].SetPath(next(f.GetPath() for f in retained if hasattr(f,'GetReference') and f.GetReference()=='C1'))
add(ROOT/'hardware/Tiny.pretty','C2','C3','1uF 25V C52923',(95.775,102.48,180.0),{'1':'VBUS','2':'GND'},'Tiny')
for p in fs['U1'].Pads():
 if not p.GetNumber() and p.IsOnLayer(k.F_Paste):p.SetSize(pt(.68,.68))
fs['U1'].SetFPIDAsString('FireFLY:PG_U1')
add(lib/'Package_SON.pretty','Texas_X2SON-4_1x1mm_P0.65mm','U2','TLV71333PDQNR',(97.885,102.8412,0.0),{'1':'USB_3V3','2':'GND','3':'VBUS','4':'VBUS','5':'GND'},'Package_SON')
add(lib/'Package_TO_SOT_SMD.pretty','SOT-363_SC-70-6','Q1','HSSK8811',(98.099,97.25,180),{'1':'VSYS','2':'GATE_USB','3':'BAT+','4':'VSYS','5':'GATE_BAT','6':'USB_3V3'},'Package_TO_SOT_SMD')
place(fs['R4'],99.859,95.8962,-90.0);place(fs['C1'],95.5,97.745,0.0)
pins(fs['U1'],{'2':'TOUCH_PA0','3':'D4','4':'GATE_BAT','7':'D2','8':'VBUS_SENSE','11':'NC_PB1','14':'GATE_USB'})
pins(fs['E1'],{'1':'TOUCH_PA0'})
pins(fs['R4'],{'1':'VSYS','2':'GATE_USB'});fs['R4'].SetValue('1M')
for ref,pos,pm in [
 ('R5',(98.74,103.9,0),{'1':'VSYS','2':'GATE_BAT'}),
 ('R6',(99.9,103.8988,90.0),{'1':'VBUS','2':'VBUS_SENSE'}),
 ('R7',(97.2,104.0062,0.0),{'1':'VBUS_SENSE','2':'GND'})]:
 add(ROOT/'hardware/Tiny.pretty','R4',ref,'1M' if ref=='R5' else '100k',pos,pm,'Tiny')
placement=OUT/'placement.json'
if placement.exists():
 for ref,pos in json.loads(placement.read_text()).items():
  if ref in fs:place(fs[ref],*pos)
sm=json.loads((OUT/'power-gpio-symbols.json').read_text())
for ref in ['U2','Q1','C3','R4','R5','R6','R7']:
 fs[ref].SetPath(k.KIID_PATH('/'+sm['sheet']+'/'+sm['symbols'][ref]))
# Retain only the verified USB contact fanout. All moved or reassigned nets reroute.
for t in list(b.GetTracks()):
 coords=[t.GetPosition()] if t.GetClass()=='PCB_VIA' else [t.GetStart(),t.GetEnd()]
 if min(k.ToMM(p.x) for p in coords)<101.8:retained.append(t);b.Remove(t)
# Ground via in the exposed-pad stencil cross, clear of every paste opening.
v=k.PCB_VIA(b);v.SetPosition(fs['U1'].GetPosition()+pt(-.48,0));v.SetWidth(k.FromMM(.45));v.SetDrill(k.FromMM(.25));v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetNet(net('GND'));b.Add(v)
# Local regulator connections do not need routing excursions.
u2=fs['U2'].GetPosition()
for nn,a,c in [('GND',(0,0),(-.43,.325)),('VBUS',(.43,-.325),(.60,-.325)),('VBUS',(.60,-.325),(.60,.325)),('VBUS',(.60,.325),(.43,.325))]:
 t=k.PCB_TRACK(b);t.SetStart(u2+pt(*a));t.SetEnd(u2+pt(*c));t.SetWidth(k.FromMM(.1));t.SetLayer(k.F_Cu);t.SetNet(net(nn));b.Add(t)
for z in b.Zones():
 if not z.GetIsRuleArea():z.UnFill()
fs['U2'].Models().clear();md=k.FP_3DMODEL();md.m_Filename='${KIPRJMOD}/models/TLV713-DQN.wrl';fs['U2'].Add3DModel(md)
for f in fs.values():
 models=[m for m in f.Models()];f.Models().clear()
 for md in models:
  if f.GetReference()!='U2':md.m_Filename=md.m_Filename.replace('${KIPRJMOD}/models/','${KIPRJMOD}/../../models/')
  f.Add3DModel(md)
 f.Reference().SetVisible(False);f.Value().SetVisible(False)
t=b.GetTitleBlock();t.SetTitle('FireFLY - 3.3 V capless LDO / GPIO power paths');t.SetRevision('PG - routing draft');b.SetTitleBlock(t)
shutil.copytree(SRC/'FireFLY.pretty',OUT/'FireFLY.pretty',dirs_exist_ok=True)
shutil.copy2(SRC/'fp-lib-table',OUT/'fp-lib-table')
settings=json.loads((SRC/'FireFLY-castellated.kicad_pro').read_text())
settings['meta']['filename']='FireFLY-power-gpio.kicad_pro'
settings['board']['design_settings']['rules']['min_text_height']=0.7
for sheet in settings['schematic']['top_level_sheets']:
 if sheet['filename']=='FireFLY-castellated.kicad_sch':
  sheet['filename']='FireFLY-power-gpio.kicad_sch';sheet['name']='FireFLY-power-gpio'
(OUT/'FireFLY-power-gpio.kicad_pro').write_text(json.dumps(settings,indent=2)+'\n')
# Archive exact local footprint variants, including the paste-cross pattern.
for ref in ['U1','U2','Q1']:
 name='PG_'+ref;fs[ref].SetFPIDAsString('FireFLY:'+name)
 f=k.FOOTPRINT(fs[ref]);f.SetReference('REF**');f.SetValue(name);f.SetOrientationDegrees(0);f.SetPosition(pt(0,0));k.FootprintSave(str(OUT/'FireFLY.pretty'),f)
from power_gpio_pad_grid import apply_board
apply_board(b,OUT/'FireFLY.pretty')
from power_gpio_logo import apply_board as apply_logo
apply_logo(b)
from power_gpio_touch import apply_board as apply_touch
apply_touch(b)
from power_gpio_silkscreen import apply_board as apply_silkscreen
retained.extend(apply_silkscreen(b))
k.SaveBoard(str(OUT/'FireFLY-power-gpio.kicad_pcb'),b)
print('Saved GPIO power board',flush=True);os._exit(0)
