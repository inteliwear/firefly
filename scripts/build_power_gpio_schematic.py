"""Derive the prototype schematic from the ordered revision, replacing power section."""
from pathlib import Path
import copy,json,uuid
from kicad_sexp import parse,dump,get,all,uq
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'hardware/variants/castellated-power-gpio';OUT.mkdir(exist_ok=True)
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
L=define('TLV71333PDQNR',[('4','IN',-10.16,0,0,2.54,'power_in'),('3','EN',-10.16,2.54,0,2.54,'input'),('1','OUT',10.16,0,180,2.54,'power_out'),('2','GND',0,-7.62,90,2.54,'power_in'),('5','EP',5.08,-7.62,90,2.54,'passive')],'(rectangle (start -7.62 5.08) (end 7.62 -5.08) (stroke (width .254) (type default)) (fill (type background)))')
# Standard KiCad PMOS graphic includes body diode; rotate the library geometry 90 degrees.
fetlib=parse(Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/Transistor_FET.kicad_sym').read_text())
fet=copy.deepcopy(next(n for n in all(fetlib,'symbol') if uq(n[1])=='Q_PMOS_GSD'))
fet[1]=q('FireFLY:HSSK8811')
def rotate(n):
 if n[0] in ['xy','at','center','start','end','mid'] and len(n)>=3:
  x,y=float(n[1]),float(n[2]);n[1:3]=[str(-y),str(x)]
  if n[0]=='at' and len(n)>3:n[3]=str((float(n[3])+90)%360)
 for c in n:
  if isinstance(c,list):rotate(c)
for sub in all(fet,'symbol'):rotate(sub)
common=all(fet,'symbol')[0];common[1]=q('HSSK8811_0_1')
unit=all(fet,'symbol')[1];unit[1]=q('HSSK8811_1_1');other=copy.deepcopy(unit);other[1]=q('HSSK8811_2_1')
for sub,nums in [(unit,{'1':'2','2':'1','3':'6'}),(other,{'1':'5','2':'4','3':'3'})]:
 for p in all(sub,'pin'):get(p,'number')[1]=q(nums[uq(get(p,'number')[1])])
fet.append(other)
for p in all(fet,'property'):
 if uq(p[1])=='Value':p[2]=q('HSSK8811')
 if uq(p[1])=='Footprint':p[2]=q('FireFLY:PG_Q1')
libs.append(fet)
ids={}
def sym(name,ref,value,x,y,fp='',unit=1,refpos=None,valpos=None):
 id=power_refs.get(ref,uid()) if unit==1 else uid();ids[ref]=ids.get(ref,id)
 rx,ry=refpos or (x+5.08,y-1.27);vx,vy=valpos or (x+6.35,y+1.27)
 body=f'(symbol (lib_id "FireFLY:{name}") (at {x} {y} 0) (unit {unit}) (in_bom yes) (on_board yes) (dnp no) (uuid "{id}") (property "Reference" "{ref}" (at {rx} {ry} 0) {ef()}) (property "Value" "{value}" (at {vx} {vy} 0) {ef()}) (property "Footprint" "{fp}" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (instances (project "FireFLY-power-gpio" (path "/{sheet}" (reference "{ref}") (unit {unit})))))'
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
text('04 / CAPLESS USB + GPIO POWER PATHS',16,158,1.8)
text('3.3 V regulator / diode fallback / active-low bypass gates',16,164)
sym('TLV71333PDQNR','U2','TLV71333PDQNR / 3.3 V',60.96,185.42,'FireFLY:PG_U2',refpos=(60.96,173.99),valpos=(60.96,177.8))
wire((22.86,185.42),(50.8,185.42));label('VBUS',(22.86,185.42))
wire((45.72,185.42),(45.72,182.88));wire((45.72,182.88),(50.8,182.88));junction((45.72,185.42))
wire((71.12,185.42),(88.9,185.42));label('USB_3V3',(72.39,185.42))
wire((60.96,193.04),(60.96,198.12));wire((66.04,193.04),(66.04,198.12));wire((60.96,198.12),(66.04,198.12));ground(60.96,198.12)
sym('C','C3','1uF / 25V',33.02,193.04,'Tiny:C2');wire((33.02,189.23),(33.02,185.42));junction((33.02,185.42));ground(33.02,196.85)
sym('HSSK8811','Q1','HSSK8811',93.98,187.96,'FireFLY:PG_Q1',refpos=(99.06,175.26),valpos=(99.06,179.07))
wire((99.06,185.42),(121.92,185.42));label('VSYS',(116.84,185.42))
sym('R','R4','1M',109.22,193.04,'Tiny:R4');wire((109.22,189.23),(109.22,185.42));junction((109.22,185.42))
wire((109.22,196.85),(109.22,201.93));wire((93.98,193.04),(93.98,201.93));wire((83.82,201.93),(109.22,201.93));junction((93.98,201.93));label('GATE_USB',(83.82,201.93))
sym('HSSK8811','Q1','HSSK8811',93.98,228.6,'FireFLY:PG_Q1',unit=2,refpos=(99.06,215.9),valpos=(99.06,219.71))
wire((68.58,226.06),(88.9,226.06));label('BAT+',(68.58,226.06));wire((99.06,226.06),(121.92,226.06));wire((121.92,185.42),(121.92,226.06))
sym('R','R5','1M',109.22,233.68,'Tiny:R4');wire((109.22,229.87),(109.22,226.06));junction((109.22,226.06))
wire((109.22,237.49),(109.22,242.57));wire((93.98,233.68),(93.98,242.57));wire((83.82,242.57),(109.22,242.57));junction((93.98,242.57));label('GATE_BAT',(83.82,242.57))
sym('R','R6','100k',33.02,220.98,'Tiny:R4');wire((33.02,217.17),(33.02,213.36));label('VBUS',(33.02,213.36))
sym('R','R7','100k',33.02,238.76,'Tiny:R4');wire((33.02,224.79),(33.02,234.95));wire((33.02,229.87),(45.72,229.87));junction((33.02,229.87));label('VBUS_SENSE',(45.72,229.87));ground(33.02,242.57)
text('LOW = channel ON; high / floating = diode fallback.',16,254,1)
text('Firmware must prevent reverse current; validate USB removal timing.',16,259,.95)
text('CR2032 input only; no charging. LED operation below 3.3 V unguaranteed.',16,264,.9)
# Reserve three unused MCU pins; physical pinout remains unchanged externally.
for y,netname in [(85.09,'GATE_USB'),(90.17,'D4'),(100.33,'D2')]:
 for n in list(base):
  if isinstance(n,list) and n[0]=='no_connect':
   at=get(n,'at')
   if abs(float(at[1])-179.07)<.001 and abs(float(at[2])-y)<.001:base.remove(n)
 wire((168.91,y),(179.07,y));label(netname,(168.91,y))
# Move only the internal MCU assignments to avoid crossing GPIO escapes.
for n in all(base,'label'):
 at=get(n,'at');x,y=float(at[1]),float(at[2])
 if 168<x<246 and 65<y<145:
  if uq(n[1])=='D4' and abs(y-95.25)<.01:n[1]=q('GATE_BAT')
  if uq(n[1])=='D2' and x>220:n[1]=q('VBUS_SENSE')
# This variant has its own MCU symbol aliases; original board libraries are untouched.
mcu=copy.deepcopy(next(n for n in all(libs,'symbol') if uq(n[1])=='Tiny:U1'))
mcu[1]=q('FireFLY:CH32X035_PG')
for sub in all(mcu,'symbol'):
 sub[1]=q(uq(sub[1]).replace('U1_','CH32X035_PG_'))
 for pin in all(sub,'pin'):
  num=uq(get(pin,'number')[1])
  if num in ['3','4','7','8']:get(pin,'name')[1]=q({'3':'PA1 / D4','4':'PA2 / GATE_BAT','7':'PA5 / D2','8':'PA6 / VBUS_SENSE'}[num])
libs.append(mcu)
for n in all(base,'symbol'):
 ps={uq(p[1]):p for p in all(n,'property')};ref=uq(ps['Reference'][2])
 if ref=='U1':get(n,'lib_id')[1]=q('FireFLY:CH32X035_PG')
 if ref=='TP5':ps['Value'][2]=q('D4 / PA1')
 if ref=='TP2':ps['Value'][2]=q('D2 / PA5')
# USB connector is an external supply; explicitly flag that rail for ERC.
F=define('PWR_FLAG',[('1','pwr',0,0,90,0,'power_out')],poly([(0,0),(0,1.27),(-1.27,1.905),(0,2.54),(1.27,1.905),(0,1.27)]))
libs[-1].insert(2,['power','global']);get(libs[-1],'pin_names').append(['hide','yes']);libs[-1].append(['pin_numbers',['hide','yes']])
sym('PWR_FLAG','#FLG010','PWR_FLAG',22.86,185.42,refpos=(22.86,179.07),valpos=(22.86,181.61))
# Purchasing metadata belongs to this prototype, not the ordered revision.
parts={'U2':('C2867340','TLV71333PDQNR'),'Q1':('C845587','HSSK8811'),'R4':('C26083','0402WGF1004TCE'),'R5':('C26083','0402WGF1004TCE'),'R6':('C25741','0402WGF1003TCE'),'R7':('C25741','0402WGF1003TCE'),'C1':('C52923','CL05A105KA5NQNC'),'C3':('C52923','CL05A105KA5NQNC'),}
for instance in all(base,'symbol'):
 props={uq(p[1]):p for p in all(instance,'property')};ref=uq(props['Reference'][2])
 if ref in ['C4','U1']:props['Footprint'][2]=q('FireFLY:PG_'+ref)
 if ref in parts:
  for key,val in zip(['LCSC','MPN'],parts[ref]):
   if key in props:props[key][2]=q(val)
   else:instance.append(['property',q(key),q(val),['at',*get(instance,'at')[1:]],['effects',['font',['size','1','1']],'hide']])
for key,val in [('title','FireFLY PG - GPIO-assisted power selection'),('rev','PG.4 / 2 mm pad grid / prototype'),('date','2026-10-19')]:
 node=get(get(base,'title_block'),key)
 if node:node[1]=q(val)
# Internal pin allocation for the routed PG.3 layout.
from power_gpio_pinmap import apply_pg3_pinmap
apply_pg3_pinmap(base)
from power_gpio_pad_grid import apply_schematic
apply_schematic(base)
for symbol in all(base, 'symbol'):
 props = {uq(p[1]): p for p in all(symbol, 'property')}
 if uq(props['Reference'][2]) == 'E1':
  props['Footprint'][2] = q('FireFLY:Touch_1.5x1.7')
# Project identity and metadata only for the new prototype.
s=dump(base).replace('"FireFLY-castellated"','"FireFLY-power-gpio"')
s=s.replace('9.5 mm prototype  |  Two copper layers  |  Twelve top-side components','10 mm overall  |  Two copper layers  |  Fifteen top-side components')
s=s.replace('Net-matched to routed board - 16 OCT 2026','GPIO power prototype - bench validation pending')
s=s.replace('D2 = PB11     D1 = PA4','D1 = PB11     D2 = PA4')
s=s.replace('PC19 is shared with the debug clock: select GPIO mode.','Board aliases D0-D4 differ from MCU port names.')
s=s.replace('USB diode + battery P-MOS / no regulator or charger','3.3 V capless LDO + GPIO-assisted HSSK8811')
(OUT/'FireFLY-power-gpio.kicad_sch').write_text(s)
(OUT/'power-gpio-symbols.json').write_text(json.dumps({'sheet':sheet,'symbols':ids},indent=2))
newlibs=[copy.deepcopy(n) for n in all(libs,'symbol') if uq(n[1]).startswith('FireFLY:')]
for n in newlibs:n[1]=q(uq(n[1]).split(':')[1])
(OUT/'FireFLY.kicad_sym').write_text(dump(['kicad_symbol_lib',['version','20250114'],['generator','"eeschema"']]+newlibs))
(OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Tiny") (type "KiCad") (uri "${KIPRJMOD}/../../Tiny.kicad_sym") (options "") (descr "Original symbols")) (lib (name "FireFLY") (type "KiCad") (uri "${KIPRJMOD}/FireFLY.kicad_sym") (options "") (descr "Power revision")))')
print('Saved native schematic',OUT/'FireFLY-power-gpio.kicad_sch')
