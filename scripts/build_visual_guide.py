from pathlib import Path
import json,math,textwrap
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,Color,white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parent.parent
P=ROOT/'hardware'
D=json.loads((P/'data/geometry.json').read_text()); F={f['ref']:f for f in D['footprints']}
FONT=Path('/System/Library/Fonts/Supplemental')
for n,f in [('Body','Arial.ttf'),('Bold','Arial Bold.ttf'),('Mono','Andale Mono.ttf')]:pdfmetrics.registerFont(TTFont(n,str(FONT/f)))
OUT=ROOT/'docs/pdf/FireFLY-visual-guide.pdf';OUT.parent.mkdir(parents=True,exist_ok=True);c=canvas.Canvas(str(OUT),pagesize=(612,792));c.setTitle('FireFLY | Visual pinout & getting started');c.setAuthor('FireFLY project')
INK='#162A36';MUTED='#596B76';BG='#F6F7F4';LINE='#D9E0DF';TEAL='#007E80';BLUE='#326FD3';GOLD='#D7AC50';ORANGE='#CA6737';PURPLE='#7552B5';GRAY='#43535C';GREEN='#184E46'
COL={'PA3':BLUE,'PA6':BLUE,'PB0':BLUE,'PB3':BLUE,'PC19':BLUE,'VSYS':ORANGE,'BAT+':'#A55D15','GND':GRAY,'TOUCH_PB1':PURPLE}
COL.update({x:BLUE for x in ['D0','D1','D2','D3','D4']})
NAME={'TP6':'D0','TP2':'D1','TP3':'D2','TP4':'D3','TP5':'D4','TP1':'VCC','TP10':'BAT','TP9':'GND'}

def t(x,y,s,size=10,font='Body',color=INK,align='left'):
 c.setFillColor(HexColor(color));c.setFont(font,size)
 getattr(c,{'left':'drawString','center':'drawCentredString','right':'drawRightString'}[align])(x,792-y,s)
def rect(x,y,w,h,fill=white,stroke=None,r=0):
 c.setFillColor(HexColor(fill) if isinstance(fill,str) else fill)
 c.setStrokeColor(HexColor(stroke or fill) if isinstance(stroke or fill,str) else (stroke or fill));c.setLineWidth(.8)
 c.roundRect(x,792-y-h,w,h,r,stroke=bool(stroke),fill=1) if r else c.rect(x,792-y-h,w,h,stroke=bool(stroke),fill=1)
def line(points,color=INK,width=1,dash=None):
 c.setStrokeColor(HexColor(color));c.setLineWidth(width);c.setDash(dash or [])
 p=c.beginPath();p.moveTo(points[0][0],792-points[0][1])
 for x,y in points[1:]:p.lineTo(x,792-y)
 c.drawPath(p);c.setDash([])
def circle(x,y,r,fill,stroke=None):
 c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(stroke or fill));c.circle(x,792-y,r,stroke=bool(stroke),fill=1)
def arrow(a,b,color=TEAL,width=2):
 line([a,b],color,width);ang=math.atan2(b[1]-a[1],b[0]-a[0]);p=c.beginPath();p.moveTo(b[0],792-b[1])
 for off in [-.48,.48]:p.lineTo(b[0]-8*math.cos(ang+off),792-(b[1]-8*math.sin(ang+off)))
 p.close();c.setFillColor(HexColor(color));c.drawPath(p,fill=1,stroke=0)
def para(x,y,s,w=520,size=10.5,leading=15,color=MUTED,font='Body'):
 words=s.split();ln='';yy=y
 for wd in words:
  trial=(ln+' '+wd).strip()
  if pdfmetrics.stringWidth(trial,font,size)>w:
   t(x,yy,ln,size,font,color);yy+=leading;ln=wd
  else:ln=trial
 if ln:t(x,yy,ln,size,font,color);yy+=leading
 return yy

def base(n,title,sub):
 rect(0,0,612,792,BG);t(36,31,'FireFLY / CH32X035',11,'Bold');t(576,31,'9.5 mm  /  REVIEW EDITION',9,'Bold',TEAL,'right')
 line([(36,45),(576,45)],LINE)
 t(36,87,title,30,'Bold');para(36,111,sub,540,10.5)
 line([(36,755),(576,755)],LINE);t(36,773,'16 OCT 2026  /  Engineering prototype - hardware not yet validated',8,'Body',MUTED);t(576,773,f'{n} / 4',9,'Bold',TEAL,'right')
def pill(x,y,s,color):
 w=pdfmetrics.stringWidth(s,'Bold',9)+18;rect(x,y,w,20,color,r=10);t(x+w/2,y+13.5,s,9,'Bold','#FFFFFF','center');return w

def board(cx,cy,s=29,side='bottom',labels=True):
 # Original PCB x increases toward USB; y is downward in top view.
 # Rotate USB upward, then mirror horizontal axis for a DIRECT underside view.
 def xy(x,y):return (cx+(-y if side=='bottom' else y)*s,cy-x*s)
 p=c.beginPath();poly=[xy(x,y) for x,y in D['outline']];p.moveTo(poly[0][0],792-poly[0][1])
 for x,y in poly[1:]:p.lineTo(x,792-y)
 p.close();c.setFillColor(HexColor(GREEN));c.setStrokeColor(HexColor('#113C36'));c.setLineWidth(1.5);c.drawPath(p,stroke=1,fill=1)
 for pad in D['pads']:
  if pad['ref']!='J1' or (1 if side=='bottom' else 0) not in pad['layers']:continue
  x,y=xy(pad['x'],pad['y']);rect(x-pad['h']*s/2,y-pad['w']*s/2,pad['h']*s,pad['w']*s,GOLD,r=.7)
 out={}
 if side=='bottom':
  for pad in D['pads']:
   if pad['ref'] not in NAME:continue
   x,y=xy(pad['x'],pad['y']);w=pad['h']*s;h=pad['w']*s;rect(x-w/2,y-h/2,w,h,COL[pad['net']],stroke='#DDE8DB',r=min(w,h)*.28)
   if labels:t(x,y+3,NAME[pad['ref']],min(10,s*.34),'Bold','#FFFFFF','center')
   out[NAME[pad['ref']]]=(x,y)
  pad=next(p for p in D['pads'] if p['ref']=='E1');x,y=xy(pad['x'],pad['y']);circle(x,y,pad['w']*s/2,'#507B6A',PURPLE)
  if labels:
   t(x,y-2,'TOUCH',min(9,s*.29),'Bold','#FFFFFF','center');t(x,y+9,'PB1',min(8,s*.25),'Body','#FFFFFF','center')
  out['TOUCH']=(x,y)
 else:
  for ref,w,h in [('U1',3,3),('SW1',2,1.6),('D1',1.3,1.3),('D2',1.3,1.3),('Q1',1.6,1),('D3',1.6,.8)]:
   f=F[ref];x,y=xy(f['x'],f['y']);isled=ref in ['D1','D2'];rect(x-h*s/2,y-w*s/2,h*s,w*s,'#F1EFE1' if isled else '#222D32',r=1.8)
   if isled:
    for i,cl in enumerate(['#D66A62','#69B7A6','#547DC6']):circle(x+(i-1)*s*.25,y,s*.1,cl)
   elif ref=='SW1':circle(x,y,s*.32,'#90A0A5')
   elif ref=='U1':t(x,y+3,'CH32',min(9,s*.42),'Bold','#FFFFFF','center')
   out[ref]=(x,y)
 return out

def chip(x,y,label,detail,color=TEAL,w=116,h=48):
 rect(x,y,w,h,'#FFFFFF',LINE,8);t(x+12,y+21,label,12,'Bold',color);t(x+12,y+37,detail,9,'Body',MUTED)

# PAGE 1
base(1,'Eight pads. One tiny board.','Direct underside view: turn the board over, keep the USB tongue pointing up.')
pill(36,137,'BOTTOM VIEW',TEAL);t(576,151,'Enlarged for clarity',9,'Body',MUTED,'right')
pts=board(306,294,28.5)
t(306,158,'USB TONGUE',9,'Bold',TEAL,'center');line([(306,164),(306,170)],TEAL)
# Physical orientation marks and dimensions.
line([(152,167.2),(152,438)],MUTED,.6);line([(148,167.2),(156,167.2)],MUTED,.6);line([(148,438),(156,438)],MUTED,.6)
c.saveState();c.translate(139,792-310);c.rotate(90);c.setFont('Body',9);c.setFillColor(HexColor(MUTED));c.drawCentredString(0,0,'9.5 mm overall');c.restoreState()
t(306,458,'Coloured pad names are added here for readability.',9,'Body',MUTED,'center')
pill(36,478,'GPIO',BLUE);pill(107,478,'POWER',ORANGE);pill(187,478,'GROUND',GRAY);pill(282,478,'TOUCH',PURPLE)
# concise table
xs=[36,108,206,576];yy=527
rect(36,509,540,25,INK,r=4);t(48,526,'PAD',9,'Bold','#FFFFFF');t(112,526,'MCU / NET',9,'Bold','#FFFFFF');t(213,526,'USE',9,'Bold','#FFFFFF')
rows=[('D0','PA3 / pin 5','Digital I/O, TIM2 CH4; ADC3 is lot-dependent'),('D1','PA6 / pin 8','Digital I/O, ADC6, TIM3 CH1'),('D2','PB0 / pin 10','Digital I/O, ADC8, UART4 TX'),('D3','PB3 / pin 12','Digital I/O, UART3 TX'),('D4','PC19 / pin 16','Digital I/O; disable debug-clock function first'),('VCC','VSYS','Supply rail output; follows USB or battery'),('BAT','BAT+','Positive battery input; use a protected 1-cell pack'),('GND','GND','Common ground / battery negative')]
for i,(a,b,desc) in enumerate(rows):
 y=534+i*23;rect(36,y,540,23,'#FFFFFF' if i%2==0 else '#EEF1ED');t(48,y+15,a,10,'Bold',COL.get({'D0':'PA3','D1':'PA6','D2':'PB0','D3':'PB3','D4':'PC19','VCC':'VSYS','BAT':'BAT+','GND':'GND'}[a]));t(112,y+15,b,9,'Mono');t(213,y+15,desc,9)
t(36,737,'D0-D4 are board aliases, not Arduino core pin numbers. Alternate functions need configuration.',8.5,'Body',MUTED)
c.showPage()
# PAGE 2
base(2,'Know your power.','VCC is the live system rail. There is no 3.3 V regulator on this board.')
rect(36,140,540,200,'#FFFFFF',LINE,12)
t(54,165,'HOW THE BOARD SELECTS POWER',10,'Bold',TEAL)
chip(54,184,'USB 5 V','VBUS from connector',w=118);chip(223,184,'Schottky','D3 blocks return flow',w=127);chip(416,222,'VCC / VSYS','MCU + both LEDs',w=142)
arrow((172,208),(220,208),ORANGE);line([(350,208),(385,208),(385,246)],ORANGE,2);arrow((385,246),(412,246),ORANGE)
chip(54,264,'BAT +','Protected 1-cell pack',w=118);chip(223,264,'P-MOS switch','Q1 selects battery',w=127);arrow((172,288),(220,288),'#A55D15');line([(350,288),(385,288),(385,246)],'#A55D15',2)
para(36,365,'USB connected: VCC is approximately USB voltage minus the diode drop. Battery only: VCC follows the cell voltage. GPIO HIGH levels follow VCC too.',540,11,16)
rect(36,417,540,174,'#FFFFFF',LINE,12);t(54,441,'CONNECT A BATTERY',12,'Bold')
rect(63,461,135,68,'#EAF0E7',TEAL,8);rect(198,482,9,24,TEAL,r=2);t(80,486,'1S protected pack',11,'Bold');t(80,506,'3.7 V nominal',10);t(80,522,'4.2 V maximum',9,'Body',MUTED)
pb=board(458,470,10,labels=False)
# label two relevant pads, direct bottom orientation remains the same as page 1.
for name in ['BAT','GND']:
 x,y=pb[name];circle(x,y,3,'#FFFFFF');t(x-7 if name=='GND' else x+8,y-9,name,8,'Bold',GRAY if name=='GND' else '#FFFFFF','right' if name=='GND' else 'left')
line([(171,462),(pb['BAT'][0],462),pb['BAT']],ORANGE,2.5);t(218,455,'+',14,'Bold',ORANGE)
line([(171,529),(390,529),(390,pb['GND'][1]),pb['GND']],GRAY,2.5);t(218,537,'-',17,'Bold',GRAY)
t(458,573,'Underside / USB up',8,'Body',MUTED,'center')
rect(36,612,540,117,'#F7E8DA',r=10);t(52,637,'Three rules for this power circuit',14,'Bold',ORANGE)
para(52,658,'1  BAT is not a charging port. Charge the pack separately.',502,10.5,16,INK)
para(52,680,'2  Match + to BAT and - to GND. Reverse polarity is not protected.',502,10.5,16,INK)
para(52,702,'3  Use a protected pack; the board has no low-voltage cutoff. RGB operation below 3.3 V is outside the listed LED supply range.',502,10.5,15,INK)
c.showPage()
# PAGE 3
base(3,'Program it. Make it respond.','Use the factory USB ISP bootloader and the CH32X035F8U6 firmware target.')
# Step cards
steps=[('01','Power off','Disconnect USB and the battery. Wait for VCC to fall.'),('02','Hold BOOT','Keep the button pressed while connecting a USB data cable.'),('03','Release + flash','Release BOOT. Use WCHISPTool USB mode and the correct HEX/BIN.'),('04','Restart','Power-cycle with BOOT released to run your application.')]
for i,(num,title,desc) in enumerate(steps):
 x=36+(i%2)*276;y=145+(i//2)*94;rect(x,y,264,82,'#FFFFFF',LINE,10);circle(x+24,y+25,13,TEAL);t(x+24,y+29,num,9,'Bold','#FFFFFF','center');t(x+46,y+29,title,13,'Bold');para(x+15,y+50,desc,235,10,14)
para(36,344,'BOOT temporarily pulls PC17 / USB D+ high through 4.7k. It is not a reset button. The USB connector still needs mechanical/electrical validation before this sequence can be tested on hardware.',540,10,15)
rect(36,397,262,235,'#FFFFFF',LINE,12);t(52,422,'TOP / COMPONENT SIDE',10,'Bold',TEAL)
pt=board(167,489,14.8,'top');t(167,433,'USB',8,'Bold',TEAL,'center')
# LED labels below true corner locations in top view
for ref,txt in [('D2','LED 2 / PA4'),('D1','LED 1 / PB11')]:
 x,y=pt[ref];line([(x,y+12),(x,580)],PURPLE,1);t(x,594,txt,8,'Bold',PURPLE,'center')
x,y=pt['SW1'];line([(x+12,y),(270,y)],MUTED,1);t(270,y-5,'BOOT',8,'Bold',MUTED,'right')
t(167,617,'The two LED data lines are independent.',9,'Body',MUTED,'center')
rect(314,397,262,235,'#FFFFFF',LINE,12);t(330,422,'ONBOARD INTERACTIONS',10,'Bold',TEAL)
t(330,451,'RGB LEDs',15,'Bold');para(330,471,'D1 LED uses PB11; D2 LED uses PA4. Each is a separate pixel, not a two-pixel chain.',228,10.5,15)
para(330,518,'Use a driver for the exact WS2816A format. Ordinary GPIO blinking will not set its colour.',228,10.5,15)
t(330,570,'Capacitive touch',15,'Bold');para(330,590,'The masked centre electrode is PB1 / ADC9. Adapt the WCH TouchKey example to channel 9; calibrate with no finger present.',228,10,14)
rect(36,650,540,81,'#E6EEEE',r=10);t(52,675,'Firmware naming matters',13,'Bold',TEAL);para(52,695,'Pad D1 means PA6. Component D1 means the RGB LED on PB11. Use MCU port names in your code. No tested Arduino board package or application firmware is supplied with this prototype.',507,10.5,15)
c.showPage()
# PAGE 4
base(4,'Your first connections.','Simple wiring examples using the actual underside pads. Always share ground.')
# Button diagram
rect(36,143,260,260,'#FFFFFF',LINE,12);t(52,169,'A pushbutton input',16,'Bold');t(52,190,'D0 / PA3  +  GND',10,'Bold',BLUE)
rect(54,218,74,35,BLUE,r=6);t(91,240,'D0 / PA3',10,'Bold','#FFFFFF','center')
rect(54,299,74,35,GRAY,r=6);t(91,321,'GND',10,'Bold','#FFFFFF','center')
line([(128,235),(212,235),(212,259)],BLUE,2);circle(212,262,3,BLUE);line([(212,269),(230,290)],INK,2);circle(212,293,3,GRAY);line([(212,296),(212,316),(128,316)],GRAY,2)
para(52,362,'Enable PA3 input pull-up. Released reads HIGH; pressed reads LOW. Debounce in software.',225,10,15)
# analog pot
rect(312,143,264,260,'#FFFFFF',LINE,12);t(328,169,'An analog control',16,'Bold');t(328,190,'D1 / PA6  +  VCC  +  GND',10,'Bold',BLUE)
for yy,lab,cl in [(230,'VCC',ORANGE),(278,'D1 / PA6',BLUE),(326,'GND',GRAY)]:rect(328,yy-14,80,28,cl,r=5);t(368,yy+4,lab,9,'Bold','#FFFFFF','center')
line([(408,230),(499,230),(499,247)],ORANGE,2);rect(493,247,12,62,'#FFFFFF',INK,1);line([(499,309),(499,326),(408,326)],GRAY,2);arrow((408,278),(490,278),BLUE,1.6)
t(517,281,'10k',9,'Mono');para(328,362,'Connect a 10k potentiometer across VCC and GND. Wiper to D1. Configure PA6 analog input / ADC6.',230,10,15)
rect(36,421,540,98,'#F7E8DA',r=10);t(52,446,'Match sensor voltage to VCC',14,'Bold',ORANGE)
para(52,467,'USB power can put VCC and GPIO HIGH near 5 V. Do not connect a 3.3 V-only sensor directly to VCC or a driven GPIO. Use a suitable regulator and level interface. Do not drive VCC externally while USB or BAT is connected.',504,10.5,15,INK)
# Notes and references compact
rect(36,538,540,92,'#FFFFFF',LINE,10);t(52,562,'D4 / PC19 needs one extra step',13,'Bold',TEAL)
para(52,581,'PC19 starts as the debug clock. Enable the AFIO clock and disable the SDI remap before configuring it as GPIO. This board has no dedicated debug pads.',505,10,14)
t(52,614,'GPIO_PinRemapConfig(GPIO_Remap_SWJ_Disable, ENABLE);',10,'Mono',INK)
t(36,654,'REFERENCE & VALIDATION',10,'Bold',TEAL)
para(36,672,'Pin positions and net names: current routed KiCad board. MCU functions: WCH CH32X035 datasheet v2.3, QFN20 pin map. LED supply: supplier listing. Examples describe intended use and are not bench-tested.',540,9,13)
links=[('WCH datasheets + examples','https://github.com/openwch/ch32x035'),('WCH USB programming tool','https://www.wch-ic.com/downloads/WCHISPTool_Setup_exe.html'),('LED supplier specification','https://jlcpcb.com/partdetail/WS2816A-1313/C22371530')]
for i,(lab,url) in enumerate(links):
 x=36+i*182;t(x,727,lab,8.5,'Bold',TEAL);c.linkURL(url,(x,792-733,x+170,792-714),relative=0)
t(36,745,'Release hold: connector compliance / fit, LED land-pattern confirmation, and hardware bring-up.',8,'Body',MUTED)
c.save();print(OUT)
