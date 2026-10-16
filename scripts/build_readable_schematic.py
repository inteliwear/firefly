from pathlib import Path
import json,re,uuid,math,shutil
ROOT=Path(__file__).resolve().parent.parent
P=ROOT/'hardware'
LIB=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols')
D=json.loads((P/'data/geometry.json').read_text()); IDS=json.loads((P/'data/schematic-ids.json').read_text()); sheet=IDS['sheet']
parts=json.loads((P/'data/bom.json').read_text()); parts={r:p for p in parts['parts'] for r in p['references']}
uid=lambda:str(uuid.uuid4()); q=lambda s:json.dumps(str(s)); items=[];instances=[];libs=[];pins={};seen=set()
class Q(str):pass
def parse(s):
 toks=iter(re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s))
 def rec(t):
  if t=='(':
   a=[]
   for t in toks:
    if t==')':return a
    a.append(rec(t))
  return Q(json.loads(t)) if t.startswith('"') else t
 return rec(next(toks))
def dump(a):
 if isinstance(a,list):return '('+' '.join(map(dump,a))+')'
 return q(a) if isinstance(a,Q) else str(a)
def get(a,key):return next(x for x in a if isinstance(x,list) and x[0]==key)
def walk(a):
 if isinstance(a,list):
  yield a
  for x in a:yield from walk(x)
def standard(lib,name,ref):
 s=(LIB/(lib+'.kicad_sym')).read_text();start=s.index('(symbol "'+name+'"');depth=0;quoted=False;esc=False
 for i in range(start,len(s)):
  c=s[i]
  if quoted:
   if esc:esc=False
   elif c=='\\':esc=True
   elif c=='"':quoted=False
  elif c=='"':quoted=True
  elif c=='(':depth+=1
  elif c==')':
   depth-=1
   if depth==0:break
 a=parse(s[start:i+1]);a[1]=Q('Tiny:'+ref)
 for t in walk(a):
  if t[0]=='symbol' and str(t[1]).startswith(name+'_'):t[1]=Q(str(t[1]).replace(name+'_',ref+'_',1))
 return a
E='(effects (font (size 1.15 1.15)))'
def text(x,y,s,size=1.3,bold=False):items.append(f'(text {q(s)} (at {x} {y} 0) (effects (font (size {size} {size}) {"(bold yes)" if bold else ""}) (justify left bottom)) (uuid "{uid()}"))')
def wire(*pts):
 for a,b in zip(pts,pts[1:]):
  if a==b:continue
  items.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
def label(x,y,net,justify='left'):
 net={'PA3':'D0','PA6':'D1','PB0':'D2','PB3':'D3','PC19':'D4'}.get(net,net)
 items.append(f'(label {q(net)} (at {x} {y} 0) (effects (font (size 1.15 1.15)) (justify {justify} bottom)) (uuid "{uid()}"))')
def nc(pt):items.append(f'(no_connect (at {pt[0]} {pt[1]}) (uuid "{uid()}"))')
def junction(x,y):items.append(f'(junction (at {x} {y}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))')
def block(x,y,w,h,num,title,sub):
 items.append(f'(rectangle (start {x} {y}) (end {x+w} {y+h}) (stroke (width .254) (type default)) (fill (type none)) (uuid "{uid()}"))')
 text(x+4,y+7,num+'  /  '+title,2,True);text(x+4,y+12,sub,1.15)
def custom(ref,w,h,pp):
 # pin tuple number, name, x, y, angle, electrical type
 pinstr=''.join(f'(pin {typ} line (at {x} {y} {ang}) (length 2.54) (name {q(name)} {E}) (number {q(num)} {E}))' for num,name,x,y,ang,typ in pp)
 return parse(f'(symbol "Tiny:{ref}" (pin_names (offset .65)) (in_bom yes) (on_board yes) (property "Reference" "{ref}" (at 0 0 0) {E}) (property "Value" "{ref}" (at 0 0 0) {E}) (symbol "{ref}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width .254) (type default)) (fill (type background)))) (symbol "{ref}_1_1" {pinstr}))')
def place(ref,a,x,y,value,angle=0,prop=None):
 libs.append(dump(a));seen.add(ref);pp={};rad=math.radians(angle)
 for t in walk(a):
  if t[0]!='pin':continue
  at=get(t,'at');px,py=float(at[1]),float(at[2]);gx=x+px*math.cos(rad)-py*math.sin(rad);gy=y-(px*math.sin(rad)+py*math.cos(rad));pp[str(get(t,'number')[1])]=(round(gx,6),round(gy,6),(float(at[3])+angle)%360)
 pins[ref]=pp
 sx=IDS['symbols'].get(ref,uid());part=parts.get(ref,{});fit='yes' if ref in parts else 'no';board='no' if ref.startswith('#') else 'yes'
 rx,ry,vx,vy=prop or (x+5,y-2,x+5,y+1)
 props=f'(property "Reference" {q(ref)} (at {rx} {ry} 0) (effects (font (size 1.27 1.27)) (justify left))) (property "Value" {q(value)} (at {vx} {vy} 0) (effects (font (size 1.15 1.15)) (justify left)))'
 if ref=='R3':props=props.replace(' 0) (effects', ' 90) (effects')
 for k,v in {'Footprint':('Tiny:'+ref if board=='yes' else ''),'LCSC':part.get('lcsc',''),'MPN':part.get('mpn','')}.items():props+=f'(property {q(k)} {q(v)} (at {x} {y} 0) (effects (font (size 1 1)) hide))'
 instances.append(f'(symbol (lib_id "Tiny:{ref}") (at {x} {y} {angle}) (unit 1) (in_bom {fit}) (on_board {board}) (dnp no) (uuid "{sx}") {props} (instances (project "FireFLY" (path "/{sheet}" (reference "{ref}") (unit 1)))))')
 return pp
def point(ref,p):return pins[ref][str(p)][:2]
gnd_count=0
def ground(x,y):
 global gnd_count
 gnd_count+=1;ref=f'#PWR{gnd_count:03}'
 place(ref,standard('power','GND',ref),x,y,'GND',prop=(x+2,y+3,x+2,y+3))
 instances[-1]=re.sub(r'(\(property "Reference".*?\(effects \(font \(size [^)]*\)\))',r'\1 hide',instances[-1])
def stub(ref,p,net,length=5.08):
 x,y,ang=pins[ref][str(p)];a=math.radians(ang);ex=round(x-length*math.cos(a),6);ey=round(y+length*math.sin(a),6);wire((x,y),(ex,ey))
 if net=='GND':
  if ang in (0,180):wire((ex,ey),(ex,ey+2.54));ey+=2.54
  ground(ex,ey)
 else:label(ex,ey,net,'right' if ang==0 else 'left')

text(14,17,'FireFLY / CH32X035',4,True);text(14,25,'9.5 mm prototype  |  Two copper layers  |  Twelve top-side components',1.7)
text(282,17,'SCHEMATIC / REVIEW EDITION',2,True);text(282,24,'Net-matched to routed board - 16 OCT 2026',1.25)
block(12,34,120,109,'01','USB INTERFACE','PCB contacts / fixed 5 V sink / independent CC resistors')
block(140,34,134,168,'02','CONTROLLER','48 MHz RISC-V / QFN20 / functional pin grouping')
block(282,34,124,109,'03','RGB + TOUCH','Separate data pins for the two corner LEDs')
block(12,151,120,115,'04','POWER SELECTION','USB diode + battery P-MOS / no regulator or charger')
block(282,151,124,51,'05','USB BOOT','Hold at power-up; release before USB communication')
block(140,210,134,56,'06','BOTTOM PADS','Direct underside view / USB tongue toward the top')
# USB connector: 14 actual pads, ordered by function.
rows=[('A1','GND'),('A12','GND'),('A4','VBUS'),('A9','VBUS'),('A5','CC1'),('A6','D+'),('A7','D-')]
rows2=[('B1','GND'),('B12','GND'),('B4','VBUS'),('B9','VBUS'),('B5','CC2'),('B6','D+'),('B7','D-')]
pp=[(n,name,-15.24,15.24-i*5.08,0,'passive') for i,(n,name) in enumerate(rows)]+[(n,name,15.24,15.24-i*5.08,180,'passive') for i,(n,name) in enumerate(rows2)]
place('J1',custom('J1',12.7,19.05,pp),60.96,81.28,'PCB USB-C',prop=(48,57,48,60))
netmap={p['pin']:p['net'] for p in D['pads'] if p['ref']=='J1'}
for n in netmap:
 if netmap[n]!='GND' and not n.endswith('5'):stub('J1',n,netmap[n])
for prefix,x in [('A',25.4),('B',96.52)]:
 a=point('J1',prefix+'1');b=point('J1',prefix+'12')
 wire(a,(x,a[1]),(x,b[1]),b);wire((x,b[1]),(x,b[1]+2.54));junction(x,b[1]);ground(x,b[1]+2.54)
for ref,x,net in [('R2',38.1,'CC1'),('R1',88.9,'CC2')]:
 place(ref,standard('Device','R',ref),x,120.65,'5.1k');src=point('J1','A5' if net=='CC1' else 'B5');wire(src,(x,src[1]),point(ref,1));label(x,110.49,net);stub(ref,2,'GND',2.54)
text(17,138,'Connector geometry / finish remain on engineering hold.',1.18)
# MCU
names={1:'VDD',2:'PA0',3:'PA1',4:'PA2',5:'PA3 / D0',6:'PA4 / LED2',7:'PA5',8:'PA6 / D1',9:'PA7',10:'PB0 / D2',11:'PB1 / TOUCH',12:'PB3 / D3',13:'PB11 / LED1',14:'PB12',15:'PC18 / SDI',16:'PC19 / D4',17:'PC16 / USB-',18:'PC17 / USB+',19:'PC14',20:'PC15',21:'EP / GND'}
pp=[('1','VDD',0,40.64,270,'power_in'),('21','EP / GND',0,-40.64,90,'power_in')]
left=[17,18,2,3,4,7,9,14,15,19,20]
for i,n in enumerate(left):pp.append((str(n),names[n],-27.94,25.4-i*5.08,0,'bidirectional'))
for n,y in [(5,25.4),(8,20.32),(10,15.24),(12,10.16),(16,5.08),(6,-5.08),(13,-10.16),(11,-20.32)]:pp.append((str(n),names[n],27.94,y,180,'bidirectional'))
place('U1',custom('U1',25.4,35.56,pp),207.01,100.33,'CH32X035F8U6',prop=(187,59,187,62))
for p in [p for p in D['pads'] if p['ref']=='U1']:
 if p['net'].startswith('NC_'):nc(point('U1',p['pin']))
 else:stub('U1',p['pin'],p['net'])
# Decoupling with explicit shared rails
for ref,x,val in [('C1',184.15,'100nF / 16V'),('C2',229.87,'1uF / 25V')]:place(ref,standard('Device','C',ref),x,163.83,val)
for rail,pn,yy,net in [('top',1,153.67,'VSYS'),('bot',2,173.99,'GND')]:
 for ref in ['C1','C2']:wire(point(ref,pn),(point(ref,pn)[0],yy))
 wire((184.15,yy),(207.01,yy),(229.87,yy));junction(207.01,yy)
 if net=='GND':ground(207.01,yy)
 else:label(207.01,yy,net)
text(148,186,'PC19 is shared with the debug clock: select GPIO mode.',1.25)
text(148,192,'Unrouted pins are intentionally marked with no-connects.',1.25)
# LEDs preserving current 5-pad mapping
lp=[('1','VDD',0,10.16,270,'power_in'),('2','DI',-12.7,2.54,0,'input'),('3','BI',-12.7,-2.54,0,'input'),('4','DO',12.7,0,180,'output'),('5','GND',0,-10.16,90,'power_in')]
for ref,x,net in [('D1',313.69,'LED1_IN'),('D2',377.19,'LED2_IN')]:
 place(ref,custom(ref,10.16,7.62,lp),x,76.2,'WS2816A-1313',prop=(x-10,61,x-10,64))
 for pin,nt in [(1,'VSYS'),(2,net)]:stub(ref,pin,nt,3.81)
 bi=point(ref,3);gp=point(ref,5);yy=gp[1]+3.81
 wire(bi,(bi[0]-2.54,bi[1]),(bi[0]-2.54,yy),(gp[0],yy),gp);junction(gp[0],yy);ground(gp[0],yy)
 nc(point(ref,4))
text(291,100,'D1 = PB11     D2 = PA4     DO pins unused',1.25)
place('E1',custom('E1',6.35,3.81,[('1','TOUCH',-8.89,0,0,'passive')]),330.2,114.3,'Masked electrode',prop=(340,112,340,115))
stub('E1',1,'TOUCH_PB1')
text(291,128,'E1: PB1 / ADC9 / TouchKey. No exposed touch copper.',1.15)
text(291,137,'LED five-pad mapping retained; verify supplier land pattern.',1.1)
# Connected power selection circuit: shared VBUS input and VSYS output rails.
place('D3',standard('Device','D_Schottky','D3'),76.2,179.07,'RB521S-30',angle=180,prop=(66,173,66,176))
wire((25.4,179.07),(43.18,179.07),point('D3',2));label(25.4,179.07,'VBUS')
wire(point('D3',1),(111.76,179.07),(111.76,223.52),(114.3,223.52));label(114.3,223.52,'VSYS')
place('Q1',standard('Transistor_FET','Q_PMOS_GSD','Q1'),78.74,213.36,'SI2101A-TP',prop=(85,209,85,212))
stub('Q1',3,'BAT+',7.62)
qs=point('Q1',2);wire(qs,(qs[0],223.52),(111.76,223.52));junction(111.76,223.52)
place('R4',standard('Device','R','R4'),43.18,222.25,'5.1k',prop=(49,222,49,225))
gx,gy=point('Q1',1)
wire((43.18,179.07),(43.18,gy),(gx,gy));junction(43.18,179.07)
wire((43.18,gy),point('R4',1));junction(43.18,gy);stub('R4',2,'GND',2.54)
text(17,242,'USB present: Q1 off; D3 supplies VSYS.',1.25)
text(17,248,'Battery only: R4 pulls gate low; Q1 supplies VSYS.',1.25)
text(17,254,'BAT polarity matters. No reverse-battery protection.',1.25)
text(17,260,'No cell charging or undervoltage disconnect.',1.25)
# Boot horizontal chain VSYS -> R3 -> BOOT_PULL -> SW1 -> USB_DP
place('R3',standard('Device','R','R3'),313.69,179.07,'4.7k',angle=90,prop=(309,171,309,174))
place('SW1',standard('Switch','SW_Push','SW1'),370.84,179.07,'BOOT',angle=180,prop=(367,170,367,173))
stub('R3',1,'VSYS',6.35);wire(point('R3',2),(340.36,179.07),point('SW1',2));label(340.36,179.07,'BOOT_PULL');stub('SW1',1,'USB_DP',6.35)
text(291,191,'Disconnect battery and USB before entering ROM ISP.',1.25)
text(291,197,'No reset button; BOOT temporarily pulls USB D+ high.',1.25)
# Physical pad constellation: direct underside, USB tongue up.
# The same two rows and left-to-right order as the board pinout guide.
for y,row in [(234.95,[('TP9','GND','GND'),('TP10','BAT','BAT+'),('TP5','D4 / PC19','D4'),('TP1','VCC','VSYS')]),(255.27,[('TP4','D3 / PB3','D3'),('TP3','D2 / PB0','D2'),('TP2','D1 / PA6','D1'),('TP6','D0 / PA3','D0')])]:
 for i,(ref,val,net) in enumerate(row):
  x=184.15+i*15.24
  place(ref,custom(ref,2.54,2.54,[('1','',0,-5.08,90,'passive')]),x,y,val,prop=(x-6,y-8,x-6,y-5));stub(ref,1,net,1.27)
text(148,237,'USB',1.3,True);text(148,242,'edge',1.15)
text(148,257,'Outer',1.3,True);text(148,262,'edge',1.15)
# Power flags attached directly to decoupling rails; no fitted components.
for i,(net,x,y) in enumerate([('VSYS',184.15,153.67),('GND',229.87,173.99)]):
 ref=f'#FLG0{i+1}';a=standard('power','PWR_FLAG',ref)
 place(ref,a,x,y,'PWR_FLAG',prop=(x,y-2,x,y-4))
 instances[-1]=re.sub(r'(\(property "(?:Reference|Value)".*?\(effects \(font \(size [^)]*\)\))',r'\1 hide',instances[-1])
text(14,278,'ENGINEERING PROTOTYPE  /  Documentation describes the current circuit; it is not a fabrication release.',1.4,True)
text(14,284,'Connector compliance and physical fit remain unresolved. Battery, touch, LEDs and firmware have not been bench-validated.',1.2)
root=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{sheet}") (paper "A3") (title_block (title "FireFLY - circuit reference") (date "2026-10-16") (rev "9p5-economy / review")) (lib_symbols {" ".join(libs)}) {" ".join(items)} {" ".join(instances)})'
backup=P/'.history'/'before-readable-schematic.kicad_sch'
backup.parent.mkdir(parents=True,exist_ok=True)
if not backup.exists():shutil.copy2(P/'FireFLY.kicad_sch',backup)
(P/'FireFLY.kicad_sch').write_text(root)
(P/'Tiny.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "eeschema") '+ ' '.join(libs).replace('(symbol "Tiny:', '(symbol "')+')')
expected={p['ref'] for p in D['pads']};assert expected<=seen,(expected-seen)
print('Schematic rebuilt:',len(expected),'PCB references; original UUIDs retained.')
