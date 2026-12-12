"""Derive the prototype schematic from the ordered revision, replacing power section."""
from pathlib import Path
import copy,json,uuid
from kicad_sexp import parse,dump,get,all,uq
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'hardware/variants/castellated-power4';OUT.mkdir(exist_ok=True)
base=parse((ROOT/'hardware/variants/castellated-10x10/FireFLY-castellated.kicad_sch').read_text())
uid=lambda:str(uuid.uuid4()); sheet=uq(get(base,'uuid')[1]); q=lambda s:json.dumps(str(s))
libs=get(base,'lib_symbols'); power_refs={}
# Preserve the original sheet and all non-power circuitry.
def inside(n):
 a=get(n,'at')
 if a:return 12<float(a[1])<132 and 151<float(a[2])<266
 pts=get(n,'pts')
 if pts:
  xy=all(pts,'xy');return xy and all_inside(xy)
 return False
def all_inside(xy):return __builtins__.all(12<float(p[1])<132 and 151<float(p[2])<266 for p in xy)
removed=[n for n in base if isinstance(n,list) and n[0] in ['text','symbol','label','wire','junction','no_connect'] and inside(n)]
for n in removed:
 if n[0]=='symbol':
  ref=next(uq(p[2]) for p in all(n,'property') if uq(p[1])=='Reference');power_refs[ref]=uq(get(n,'uuid')[1])
 base.remove(n)
# One 1 uF bypass on VSYS; remove the parallel 100 nF / 1 uF pair.
for n in list(base):
 if not isinstance(n,list):continue
 if n[0]=='symbol':
  props={uq(p[1]):p for p in all(n,'property')};ref=uq(props['Reference'][2])
  if ref=='C2':base.remove(n)
  if ref=='C1':
   for key,value in [('Value','1uF / 25V'),('Footprint','Tiny:C2'),('LCSC','C52923'),('MPN','CL05A105KA5NQNC')]:props[key][2]=q(value)
  if ref=='#FLG02':
   get(n,'at')[1]='184.15'
   for p in props.values():get(p,'at')[1]=str(float(get(p,'at')[1])-45.72)
 if n[0]=='wire':
  xy=all(get(n,'pts'),'xy')
  if any(abs(float(t[1])-229.87)<.001 and 150<float(t[2])<180 for t in xy):base.remove(n)
 if n[0]=='junction' and get(n,'at')[1]=='207.01' and get(n,'at')[2] in ['153.67','173.99']:base.remove(n)
def ef(size=1):return f'(effects (font (size {size} {size})))'
def poly(ps):return '(polyline (pts '+''.join(f'(xy {x} {y})' for x,y in ps)+') (stroke (width .254) (type default)) (fill (type none)))'
def define(name,pins,graphics):
 d=parse(f'(symbol "FireFLY:{name}" (pin_names (offset .6)) (property "Reference" "U" (at 0 0 0) {ef()}) (property "Value" "{name}" (at 0 0 0) {ef()}) (symbol "{name}_0_1" {graphics}) (symbol "{name}_1_1" '+''.join(f'(pin {typ} line (at {x} {y} {a}) (length {length}) (name "{pn}" {ef()}) (number "{num}" {ef()}))' for num,pn,x,y,a,length,typ in pins)+'))')
 libs.append(d);return pins
R=define('R',[('1','',0,3.81,270,1.27,'passive'),('2','',0,-3.81,90,1.27,'passive')],'(rectangle (start -1.016 2.54) (end 1.016 -2.54) (stroke (width .254) (type default)) (fill (type none)))')
C=define('C',[('1','',0,3.81,270,3.05,'passive'),('2','',0,-3.81,90,3.05,'passive')],poly([(-2.54,.76),(2.54,.76)])+poly([(-2.54,-.76),(2.54,-.76)]))
G=define('GND',[('1','GND',0,0,270,0,'power_in')],poly([(0,0),(0,-1.27),(-1.27,-1.27),(0,-2.54),(1.27,-1.27),(0,-1.27)]))
libs[-1].insert(2,['power','global']);get(libs[-1],'pin_names').append(['hide','yes']);libs[-1].append(['pin_numbers',['hide','yes']])
L=define('SL73AL40SA',[('3','IN',-10.16,0,0,2.54,'power_in'),('2','OUT',10.16,0,180,2.54,'power_out'),('1','GND',0,-7.62,90,2.54,'power_in')],'(rectangle (start -7.62 5.08) (end 7.62 -5.08) (stroke (width .254) (type default)) (fill (type background)))')
# Standard KiCad PMOS graphic includes body diode; rotate the library geometry 90 degrees.
fetlib=parse(Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/Transistor_FET.kicad_sym').read_text())
fet=copy.deepcopy(next(n for n in all(fetlib,'symbol') if uq(n[1])=='Q_PMOS_GSD'))
fet[1]=q('FireFLY:KY6801')
def rotate(n):
 if n[0] in ['xy','at','center','start','end','mid'] and len(n)>=3:
  x,y=float(n[1]),float(n[2]);n[1:3]=[str(-y),str(x)]
  if n[0]=='at' and len(n)>3:n[3]=str((float(n[3])+90)%360)
 for c in n:
  if isinstance(c,list):rotate(c)
for sub in all(fet,'symbol'):rotate(sub)
common=all(fet,'symbol')[0];common[1]=q('KY6801_0_1')
unit=all(fet,'symbol')[1];unit[1]=q('KY6801_1_1');other=copy.deepcopy(unit);other[1]=q('KY6801_2_1')
for sub,nums in [(unit,{'1':'1','2':'5','3':'6'}),(other,{'1':'3','2':'2','3':'4'})]:
 for p in all(sub,'pin'):get(p,'number')[1]=q(nums[uq(get(p,'number')[1])])
fet.append(other)
for p in all(fet,'property'):
 if uq(p[1])=='Value':p[2]=q('KY6801')
 if uq(p[1])=='Footprint':p[2]=q('FireFLY:SOT-23-6-compact')
libs.append(fet)
ids={}
def sym(name,ref,value,x,y,fp='',unit=1,refpos=None,valpos=None):
 id=power_refs.get(ref,uid()) if unit==1 else uid();ids[ref]=ids.get(ref,id)
 rx,ry=refpos or (x+5.08,y-1.27);vx,vy=valpos or (x+6.35,y+1.27)
 body=f'(symbol (lib_id "FireFLY:{name}") (at {x} {y} 0) (unit {unit}) (in_bom yes) (on_board yes) (dnp no) (uuid "{id}") (property "Reference" "{ref}" (at {rx} {ry} 0) {ef()}) (property "Value" "{value}" (at {vx} {vy} 0) {ef()}) (property "Footprint" "{fp}" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (instances (project "FireFLY-power4" (path "/{sheet}" (reference "{ref}") (unit {unit})))))'
 n=parse(body)
 if ref.startswith('#'):
  get(n,'in_bom')[1]='no';get(n,'on_board')[1]='no';get(all(n,'property')[0],'effects').append('hide')
 base.append(n);return id
def wire(a,b):
 if a==b:return
 base.append(parse(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{uid()}"))'))
def label(name,p):base.append(parse(f'(label {q(name)} (at {p[0]} {p[1]} 0) (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid()}"))'))
def junction(p):base.append(parse(f'(junction (at {p[0]} {p[1]}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))'))
def nc(p):base.append(parse(f'(no_connect (at {p[0]} {p[1]}) (uuid "{uid()}"))'))
def text(s,x,y,size=1.1):base.append(parse(f'(text {q(s)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid "{uid()}"))'))
gn=20
def ground(x,y):
 global gn
 gn+=1;wire((x,y),(x,y+2.54));sym('GND',f'#PWR0{gn}','GND',x,y+2.54,refpos=(x,y+6.35),valpos=(x,y+6.35))
text('04 / USB REGULATOR + BATTERY SELECTION',16,158,1.8)
text('4 V LDO first; variable VCC after body diode',16,164)
sym('SL73AL40SA','U2','SL73AL40SA / 4 V',60.96,185.42,'FireFLY:SOT-23-compact',refpos=(60.96,173.99),valpos=(60.96,177.8))
wire((22.86,185.42),(50.8,185.42));label('VBUS',(22.86,185.42))
wire((71.12,185.42),(88.9,185.42));label('USB_4V',(72.39,185.42));ground(60.96,193.04)
for ref,x,val in [('C3',33.02,'1uF / 25V'),('C4',78.74,'4.7uF / 10V')]:
 sym('C',ref,val,x,193.04,'Tiny:C2');wire((x,189.23),(x,185.42));junction((x,185.42));ground(x,196.85)
sym('KY6801','Q1','KY6801',93.98,187.96,'FireFLY:SOT-23-6-compact',refpos=(99.06,175.26),valpos=(99.06,179.07))
wire((99.06,185.42),(116.84,185.42));label('VSYS',(116.84,185.42));wire((93.98,193.04),(104.14,193.04));wire((104.14,193.04),(104.14,185.42));junction((104.14,185.42))
text('G = S: channel OFF; body diode only',79,206,0.9)
sym('KY6801','Q1','KY6801',93.98,223.52,'FireFLY:SOT-23-6-compact',unit=2,refpos=(99.06,210.82),valpos=(99.06,214.63))
wire((68.58,220.98),(88.9,220.98));label('BAT+',(68.58,220.98));wire((99.06,220.98),(116.84,220.98));wire((116.84,185.42),(116.84,220.98));junction((116.84,185.42))
wire((93.98,228.6),(93.98,233.68));wire((66.04,233.68),(93.98,233.68));label('USB_4V',(66.04,233.68));junction((78.74,233.68))
sym('R','R4','10k',78.74,242.57,'Tiny:R4');wire((78.74,233.68),(78.74,238.76));ground(78.74,246.38)
text('USB present: Q1B off. Battery only: Q1B on.',16,211,1)
text('No charger or reverse-battery protection.',16,217,1)
text('VCC = 4 V - Vf(I,T) on USB; NOT regulated 3.3 V.',16,258,1)
text('Verify sensor limits, USB PHY setup and power handover on hardware.',16,263,.95)
# Move explanatory notes away from the drawn battery wire.
for n in base:
 if isinstance(n,list) and n[0]=='text' and len(n)>1 and uq(n[1]).startswith('No charger'):
  get(n,'at')[2]='225'
# USB connector is an external supply; explicitly flag that rail for ERC.
F=define('PWR_FLAG',[('1','pwr',0,0,90,0,'power_out')],poly([(0,0),(0,1.27),(-1.27,1.905),(0,2.54),(1.27,1.905),(0,1.27)]))
libs[-1].insert(2,['power','global']);get(libs[-1],'pin_names').append(['hide','yes']);libs[-1].append(['pin_numbers',['hide','yes']])
sym('PWR_FLAG','#FLG010','PWR_FLAG',22.86,185.42,refpos=(22.86,179.07),valpos=(22.86,181.61))
# Purchasing metadata belongs to this prototype, not the ordered revision.
parts={'U2':('C53207067','SL73AL40SA'),'Q1':('C3029283','KY6801'),'R4':('C25744','0402WGF1002TCE'),'C1':('C52923','CL05A105KA5NQNC'),'C3':('C52923','CL05A105KA5NQNC'),'C4':('C23733','CL05A475MP5NRNC')}
for instance in all(base,'symbol'):
 props={uq(p[1]):p for p in all(instance,'property')};ref=uq(props['Reference'][2])
 if ref in ['C4','U1']:props['Footprint'][2]=q('FireFLY:P4_'+ref)
 if ref in parts:
  for key,val in zip(['LCSC','MPN'],parts[ref]):
   if key in props:props[key][2]=q(val)
   else:instance.append(['property',q(key),q(val),['at',*get(instance,'at')[1:]],['effects',['font',['size','1','1']],'hide']])
for key,val in [('title','FireFLY P4 - USB regulator and battery selection'),('rev','P4 / prototype / variable VCC'),('date','2026-10-19')]:
 node=get(get(base,'title_block'),key)
 if node:node[1]=q(val)
# Project identity and metadata only for the new prototype.
s=dump(base).replace('"FireFLY-castellated"','"FireFLY-power4"')
s=s.replace('USB diode + battery P-MOS / no regulator or charger','4 V LDO + KY6801 / variable VCC')
(OUT/'FireFLY-power4.kicad_sch').write_text(s)
(OUT/'power4-symbols.json').write_text(json.dumps({'sheet':sheet,'symbols':ids},indent=2))
newlibs=[copy.deepcopy(n) for n in all(libs,'symbol') if uq(n[1]).startswith('FireFLY:')]
for n in newlibs:n[1]=q(uq(n[1]).split(':')[1])
(OUT/'FireFLY.kicad_sym').write_text(dump(['kicad_symbol_lib',['version','20250114'],['generator','"eeschema"']]+newlibs))
(OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Tiny") (type "KiCad") (uri "${KIPRJMOD}/../../Tiny.kicad_sym") (options "") (descr "Original symbols")) (lib (name "FireFLY") (type "KiCad") (uri "${KIPRJMOD}/FireFLY.kicad_sym") (options "") (descr "Power revision")))')
print('Saved native schematic',OUT/'FireFLY-power4.kicad_sch')
