"""Editable, single-sheet carrier circuit with standard passive graphics."""
from pathlib import Path
import uuid,json
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'hardware/carrier-cr2032';uid=lambda:str(uuid.uuid4());sheet=uid();lib=[];items=[];instances=[];ids={};connections={}
def ef(size=1):return f'(effects (font (size {size} {size})))'
def poly(points):return '(polyline (pts '+''.join(f'(xy {x} {y})' for x,y in points)+') (stroke (width .254) (type default)) (fill (type none)))'
def rect(x0,y0,x1,y1):return f'(rectangle (start {x0} {y0}) (end {x1} {y1}) (stroke (width .254) (type default)) (fill (type background)))'
def define(name,pins,graphics):
 lib.append(f'(symbol "Carrier:{name}" (pin_names (offset .6)) (property "Reference" "U" (at 0 0 0) {ef()}) (property "Value" "{name}" (at 0 0 0) {ef()}) (symbol "{name}_0_1" {graphics}) (symbol "{name}_1_1" '+''.join(f'(pin {typ} line (at {x} {y} {a}) (length {length}) (name "{pn}" {ef()}) (number "{num}" {ef()}))' for num,pn,x,y,a,length,typ in pins)+'))')
 if name=='GND':lib[-1]=lib[-1].replace('(pin_names (offset .6))','(power global) (pin_names (offset 0) (hide yes)) (pin_numbers (hide yes))')
 return pins
R=define('R',[('1','',0,3.81,270,1.27,'passive'),('2','',0,-3.81,90,1.27,'passive')],rect(-1.016,2.54,1.016,-2.54))
C=define('C',[('1','',0,3.81,270,3.05,'passive'),('2','',0,-3.81,90,3.05,'passive')],poly([(-2.54,.76),(2.54,.76)])+poly([(-2.54,-.76),(2.54,-.76)]))
BAT=define('Battery',[('1','+',0,3.81,270,3.05,'power_out'),('3','+',0,3.81,270,3.05,'passive'),('2','-',0,-3.81,90,3.05,'power_out')],poly([(-2.54,.76),(2.54,.76)])+poly([(-1.27,-.76),(1.27,-.76)]))
GND=define('GND',[('1','GND',0,0,270,0,'power_in')],poly([(0,0),(0,-1.27),(-1.27,-1.27),(0,-2.54),(1.27,-1.27),(0,-1.27)]))
TP=define('Pad',[('1','',0,-2.54,90,2.54,'passive')],f'(circle (center 0 0) (radius 1.016) (stroke (width .254) (type default)) (fill (type none)))')
MP=define('FireFLY',[
 ('7','BAT',-7.62,20.32,270,5.08,'power_in'),('6','VCC',15.24,10.16,180,5.08,'power_out'),('8','GND',0,-25.4,90,5.08,'power_in'),
 ('1','D0 / PB3',15.24,2.54,180,5.08,'bidirectional'),('2','D1 / PB0',15.24,-2.54,180,5.08,'bidirectional'),('3','D2 / PA6',15.24,-7.62,180,5.08,'input'),('4','D3 / PA3',15.24,-12.7,180,5.08,'bidirectional'),('5','D4 / PA2',15.24,-17.78,180,5.08,'bidirectional')],rect(-12.7,15.24,10.16,-20.32))
LP=define('LDO',[('4','VIN',-10.16,0,0,2.54,'power_in'),('1','VOUT',10.16,0,180,2.54,'power_out'),('2','GND',0,-7.62,90,2.54,'power_in'),('3','EN',-10.16,-2.54,0,2.54,'input'),('5','EP',5.08,-7.62,90,2.54,'power_in')],rect(-7.62,5.08,7.62,-5.08))
SP=define('SC7A20H',[
 ('2','SDA',-15.24,7.62,0,5.08,'bidirectional'),('12','SCL',-15.24,2.54,0,5.08,'input'),('4','NC / tie GND',-15.24,-7.62,0,5.08,'passive'),
 ('3','VDDIO',-5.08,20.32,270,5.08,'power_in'),('7','VDD',5.08,20.32,270,5.08,'power_in'),
 ('5','INT1',15.24,7.62,180,5.08,'output'),('10','CS',15.24,2.54,180,5.08,'input'),('1','SDO / SA0',15.24,-2.54,180,5.08,'input'),('6','INT2',15.24,-7.62,180,5.08,'output'),('11','NC',15.24,-12.7,180,5.08,'no_connect'),
 ('8','GNDIO',-2.54,-20.32,90,5.08,'power_in'),('9','GND',2.54,-20.32,90,5.08,'power_in')],rect(-10.16,15.24,10.16,-15.24))
def sym(name,pins,ref,value,x,y,fp='',bom=True,board=True):
 id=uid();ids[ref]=id
 rx,ry,vx,vy=x+3.81,y-2.54,x+3.81,y
 if name=='FireFLY':rx,ry,vx,vy=x,y-25.4,x,y-22.86
 if name=='SC7A20H':rx,ry,vx,vy=x+15.24,y-17.78,x,y+30.48
 if name=='LDO':rx,ry,vx,vy=x,y-10.16,x,y-7.62
 if name=='GND':rx,ry,vx,vy=x,y+5.08,x,y+5.08
 pf=ef() if name not in ['R','C','Battery','Pad'] else '(effects (font (size 1 1)) (justify left))'
 instances.append(f'(symbol (lib_id "Carrier:{name}") (at {x} {y} 0) (unit 1) (in_bom {"yes" if bom else "no"}) (on_board {"yes" if board else "no"}) (dnp no) (uuid "{id}") (property "Reference" "{ref}" (at {rx} {ry} 0) {pf}) (property "Value" "{value}" (at {vx} {vy} 0) {pf}) (property "Footprint" "{fp}" (at {x} {y} 0) (effects (font (size 1 1)) hide)) (instances (project "FireFLY-CR2032" (path "/{sheet}" (reference "{ref}") (unit 1)))))')
 if name=='GND':instances[-1]=instances[-1].replace(f'(property \"Reference\" \"{ref}\" (at {rx} {ry} 0) {ef()})', f'(property \"Reference\" \"{ref}\" (at {rx} {ry} 0) (effects (font (size 1 1)) hide))')
 connections[ref]={num:(round(x+px,4),round(y-py,4)) for num,_,px,py,*_ in pins};return connections[ref]
def wire(a,c):
 if a==c:return
 items.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {c[0]} {c[1]})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
def junction(p):items.append(f'(junction (at {p[0]} {p[1]}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))')
def label(n,p):items.append(f'(label "{n}" (at {p[0]} {p[1]} 0) (effects (font (size 1 1)) (justify left bottom)) (uuid "{uid()}"))')
def nc(p):items.append(f'(no_connect (at {p[0]} {p[1]}) (uuid "{uid()}"))')
def note(t,x,y,size=1.27):items.append(f'(text "{t}" (at {x} {y} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid "{uid()}"))')
gn=0
def ground(p):
 global gn
 gn+=1;sym('GND',GND,f'#PWR{gn:03}','GND',p[0],p[1]+2.54,bom=False,board=False);wire(p,(p[0],p[1]+2.54))
# Actual connected power path, battery to module selection to sensor-only regulator.
m=sym('FireFLY',MP,'M1','FireFLY castellated 10x10',50.8,81.28,'Carrier:FireFLY_Castellated')
bt=sym('Battery',BAT,'BT1','MY-2032-08-R / CR2032',25.4,50.8,'Carrier:MY-2032-08-R')
wire(bt['1'],(25.4,40.64));wire((25.4,40.64),(43.18,40.64));wire((43.18,40.64),m['7']);label('BAT',(43.18,40.64));ground(bt['2']);ground(m['8'])
wire(m['6'],(81.28,71.12));label('VCC',(81.28,71.12))
u=sym('LDO',LP,'U2','TPS7A0233PDQNR',114.3,45.72,'Package_SON:Texas_X2SON-4_1x1mm_P0.65mm')
wire(u['4'],(93.98,45.72));label('VCC',(93.98,45.72));ground(u['2']);ground(u['5'])
wire(u['3'],(101.6,48.26));wire((101.6,48.26),(101.6,45.72));junction((101.6,45.72))
wire(u['1'],(226.06,45.72));label('3V3',u['1'])
for ref,x,net in [('C1',93.98,'VCC'),('C2',134.62,'3V3'),('C3',213.36,'3V3'),('C4',226.06,'3V3')]:
 p=sym('C',C,ref,'1u' if ref in ['C1','C2'] else '100n',x,55.88,'Capacitor_SMD:C_0402_1005Metric');wire(p['1'],(x,45.72));junction((x,45.72));ground(p['2'])
s=sym('SC7A20H',SP,'U1','SC7A20HTR',190.5,86.36,'Package_LGA:LGA-12_2x2mm_P0.5mm')
for pin in ['3','7']:
 wire(s[pin],(s[pin][0],45.72));junction((s[pin][0],45.72))
for ref,x,pin,net in [('R1',139.7,'2','D0'),('R2',152.4,'12','D1')]:
 p=sym('R',R,ref,'4.7k',x,66.04,'Resistor_SMD:R_0402_1005Metric');wire(p['1'],(x,45.72));junction((x,45.72));wire(p['2'],(x,s[pin][1]));junction((x,s[pin][1]));mp='1' if net=='D0' else '2';wire(m[mp],s[pin]);label(net,(83.82,s[pin][1]))
for pin,net in [('3','D2'),('4','D3'),('5','D4')]:wire(m[pin],(81.28,m[pin][1]));label(net,(81.28,m[pin][1]))
for pin,net in [('5','D2'),('10','3V3'),('1','3V3')]:wire(s[pin],(218.44,s[pin][1]));label(net,(218.44,s[pin][1]))
for pin in ['4','8','9']:ground(s[pin])
for pin in ['6','11']:nc(s[pin])
# Prototyping pads: same three-by-four constellation as the PCB.
for col in range(3):
 for row in range(4):
  net=[['VCC','BAT','GND','3V3'],['P1','P2','P3','P4'],['D3','D2','D1','D0']][col][row]
  pp=sym('Pad',TP,f'TP{col*4+row+1}',net,114.3+col*25.4,132.08+row*12.7,'Carrier:Proto_1.3',bom=False)
  if col==1:nc(pp['1'])
  else:wire(pp['1'],(pp['1'][0],pp['1'][1]+2.54));label(net,(pp['1'][0],pp['1'][1]+2.54))
pp=sym('Pad',TP,'TP13','D4',190.5,132.08,'Carrier:Proto_1.3',bom=False);wire(pp['1'],(190.5,137.16));label('D4',(190.5,137.16))
note('FireFLY / COIN CARRIER',15.24,15.24,2.54)
note('20 mm round body + pendant eye | two copper layers | CR2032 underside',15.24,22.86)
note('POWER',15.24,33.02,1.5);note('ACCELEROMETER',172.72,33.02,1.5);note('SMD PROTOTYPING / 2 mm pitch',111.76,121.92,1.5)
note('USB uses the module\'s power selection. No battery charger.',15.24,124.46)
note('SDA = D0; SCL = D1; INT1 = D2. D3 / D4 remain free.',15.24,132.08)
note('Use software I2C, open-drain with internal pull-ups OFF.',15.24,139.7)
note('Sensor pull-ups are 3V3. Never drive SDA / SCL to VCC.',15.24,147.32)
note('3V3 follows the cell below regulator dropout.',15.24,154.94)
note('Fit FireFLY by hand; clip takes a replaceable CR2032.',15.24,162.56)
note('Prototype: verify cable fit and cell retention before ordering.',15.24,177.8)
(P/'FireFLY-CR2032.kicad_sch').write_text(f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{sheet}") (paper "A4") (title_block (title "FireFLY CR2032 pendant carrier") (rev "A - prototype")) (lib_symbols {"".join(lib)}) {"".join(items)} {"".join(instances)})')
(P/'schematic-map.json').write_text(json.dumps({'sheet':sheet,'symbols':ids},indent=2))
print('Schematic saved')

(P/'Carrier.kicad_sym').write_text('(kicad_symbol_lib (version 20250114) (generator \"eeschema\") '+''.join(t.replace('Carrier:','') for t in lib)+')')
(P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name \"Carrier\") (type \"KiCad\") (uri \"${KIPRJMOD}/Carrier.kicad_sym\") (options \"\") (descr \"Carrier symbols\")))')
