"""Build the 20 mm FireFLY CR2032 carrier. Run with KiCad's Python."""
from pathlib import Path
import pcbnew as k, wx, os, json, math
from shapely.geometry import Point, box
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'hardware/carrier-cr2032'; REPORT=ROOT/'reports/carrier-cr2032'
LIB=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')
app=wx.AppConsole();b=k.BOARD();b.SetCopperLayerCount(2);b.GetDesignSettings().SetBoardThickness(k.FromMM(1.6))
def pt(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def mm(v):return k.ToMM(v)
nets={}
for n in ['GND','BAT','VCC','3V3','D0','D1','D2','D3','D4','NC_INT2','NC_11']+[f'P{i}' for i in range(1,5)]:
 nobj=k.NETINFO_ITEM(b,n);b.Add(nobj);nets[n]=nobj
fs={}; padsdata=[]
def text(s,x,y,size=.65,layer=k.F_SilkS):
 t=k.PCB_TEXT(b);t.SetText(s);t.SetPosition(pt(x,y));t.SetTextSize(pt(size,size));t.SetTextThickness(k.FromMM(.12));t.SetLayer(layer);t.SetMirrored(layer==k.B_SilkS);b.Add(t);return t
def footprint(ref,val,x,y,lib=None,rot=0,netmap=None,code='',manual=False):
 f=k.FootprintLoad(str(LIB/(lib.split(':')[0]+'.pretty')),lib.split(':')[1]) if lib else k.FOOTPRINT(b)
 f.SetReference(ref);f.SetValue(val);f.SetPosition(pt(x,y));f.SetOrientationDegrees(rot);f.Reference().SetVisible(False);f.Value().SetVisible(False)
 # LCSC codes are exported in the matching BOM.
 if manual:f.SetExcludedFromPosFiles(True)
 if lib:
  f.SetFPIDAsString(lib)
  for p in f.Pads():
   if netmap and p.GetNumber() in netmap:p.SetNet(nets[netmap[p.GetNumber()]])
 b.Add(f);fs[ref]=f
 return f
def pad(f,num,x,y,w,h,net,layer=k.F_Cu,drill=0,paste=False):
 p=k.PAD(f);p.SetNumber(str(num));p.SetPosition(pt(x,y));p.SetSize(pt(w,h));p.SetShape(k.PAD_SHAPE_ROUNDRECT);p.SetRoundRectRadiusRatio(.25)
 if drill:
  p.SetAttribute(k.PAD_ATTRIB_NPTH);p.SetShape(k.PAD_SHAPE_CIRCLE);p.SetDrillSize(pt(drill,drill));p.SetLayerSet(k.LSET.AllCuMask());p.SetNetCode(0)
 else:
  p.SetAttribute(k.PAD_ATTRIB_SMD);ls=k.LSET();ls.AddLayer(layer);ls.AddLayer(k.F_Mask if layer==k.F_Cu else k.B_Mask)
  if paste:ls.AddLayer(k.F_Paste if layer==k.F_Cu else k.B_Paste)
  p.SetLayerSet(ls);p.SetNet(nets[net])
 f.Add(p);return p
def line(a,c,layer=k.F_Fab,width=.1):
 s=k.PCB_SHAPE();s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(pt(*a));s.SetEnd(pt(*c));s.SetLayer(layer);s.SetWidth(k.FromMM(width));b.Add(s)
# Main circle plus rounded pendant eye; routed USB opening with 0.5 mm corner radii.
body=Point(100,100).buffer(10,resolution=180)
eye=Point(88.4,100).buffer(2.7,resolution=64)
neck=box(88.4,98,92.5,102)
outline=unary_union([body,eye,neck,box(96.5,88,103.5,112).buffer(-.3).buffer(.3,resolution=24)]).buffer(.3,resolution=16).buffer(-.3,resolution=16)
# 8.8 mm shell channel reaches 1.7 mm further in; outer mouth clears cable molding.
notch=unary_union([box(103.4,95.6,113,104.4).buffer(-.35).buffer(.35,resolution=24),box(105.1,93.8,113,106.2).buffer(-.5).buffer(.5,resolution=24)])
outline=outline.difference(notch).simplify(.003,preserve_topology=True)
points=list(outline.exterior.coords)
for a,c in zip(points,points[1:]):line(a,c,k.Edge_Cuts,.05)
f=footprint('H1','Lanyard eye 2 mm / reinforced',88.4,100,manual=True);pad(f,'',88.4,100,2,2,None,drill=2);f.SetExcludedFromBOM(True)
# Source footprint mapped without mirroring, USB pointing right.
f=footprint('M1','FireFLY castellated 10x10',99.3,100,manual=True)
f.SetFPIDAsString('Carrier:FireFLY_Castellated')
module=[('1','D0',99.15,103.5,1.8,1.5),('2','D1',99.15,101.1667,1.8,1.5),('3','D2',99.15,98.8333,1.8,1.5),('4','D3',99.15,96.5,1.8,1.5),('5','D4',101.075,94.65,1.5,1.3),('6','VCC',103.075,94.65,1.5,1.3),('7','BAT',103.075,105.35,1.5,1.3),('8','GND',101.075,105.35,1.5,1.3)]
for num,net,x,y,w,h in module:pad(f,num,x,y,w,h,net)
model=k.FP_3DMODEL();model.m_Filename='${KIPRJMOD}/models/FireFLY-module.wrl';model.m_Offset.z=.12;f.Add3DModel(model)
for a,c in [((99.3,95),(104.85,95)),((104.85,95),(104.85,96.65)),((104.85,96.65),(109.3,96.65)),((109.3,96.65),(109.3,103.35)),((109.3,103.35),(104.85,103.35)),((104.85,103.35),(104.85,105)),((104.85,105),(99.3,105)),((99.3,105),(99.3,95))]:line(a,c)
# Reuse the exact released footprint dimensions as the assembly source of truth.
source=k.LoadBoard(str(ROOT/'hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb'))
maprefs={'1':'TP4','2':'TP3','3':'TP2','4':'TP6','5':'TP5','6':'TP1','7':'TP10','8':'TP9'}
sourcefs={f.GetReference():f for f in source.GetFootprints()}
# Replaceable CR2032 retainer, MYOUNG MY-2032-08-R, JLCPCB C964832.
# 21.75 mm solder-land pitch and 1.75 x 5.6 mm lands from manufacturer drawing.
f=footprint('BT1','MY-2032-08-R / CR2032',100,100)
f.SetFPIDAsString('Carrier:MY-2032-08-R')
for num,y in [('1',89.125),('3',110.875)]:
 p=pad(f,num,100,y,5.6,1.75,'BAT',k.B_Cu);p.SetShape(k.PAD_SHAPE_RECT)
 # Paste belongs only under the clip feet, not the cell contact.
 ls=p.GetLayerSet();ls.AddLayer(k.B_Paste);p.SetLayerSet(ls)
p=pad(f,'2',97.5,100,6,6,'GND',k.B_Cu);p.SetShape(k.PAD_SHAPE_CIRCLE)
for filename in ['CR2032.step','MY-2032-08-envelope.step']:
 model=k.FP_3DMODEL();model.m_Filename='${KIPRJMOD}/models/'+filename;model.m_Offset.z=.035 if filename=='CR2032.step' else 0;f.Add3DModel(model)
f.SetLayer(k.B_Cu)
# Sensor: package pad 4 must be grounded, 11 left open. Address 0x19.
footprint('U1','SC7A20HTR',96.1,106.1,'Package_LGA:LGA-12_2x2mm_P0.5mm',netmap={'1':'3V3','2':'D0','3':'3V3','4':'GND','5':'D2','6':'NC_INT2','7':'3V3','8':'GND','9':'GND','10':'3V3','11':'NC_11','12':'D1'},code='C19274408')
footprint('U2','TPS7A0233PDQNR',99,92.5,'Package_SON:Texas_X2SON-4_1x1mm_P0.65mm',netmap={'1':'3V3','2':'GND','3':'VCC','4':'VCC','5':'GND'},code='C2860046')
fs['U2'].Models().clear();model=k.FP_3DMODEL();model.m_Filename='${KIPRJMOD}/models/TPS7A02.wrl';fs['U2'].Add3DModel(model)
for ref,x,y,rot in [('R1',96,103.25,90),('R2',97.7,103.25,90)]:
 footprint(ref,'4.7k',x,y,'Resistor_SMD:R_0402_1005Metric',rot,{'1':'3V3','2':'D0' if ref=='R1' else 'D1'},'C25900')
for ref,val,x,y,rot,net,code in [('C1','1u',101.5,92.5,90,'VCC','C52923'),('C2','1u',96.5,92.5,90,'3V3','C52923'),('C3','100n',93.8,104.8,0,'3V3','C1525'),('C4','100n',98.3,107.4,0,'3V3','C1525')]:
 footprint(ref,val,x,y,'Capacitor_SMD:C_0402_1005Metric',rot,{'1':net,'2':'GND'},code)
# Prototyping: two signal/power columns plus isolated solder islands.
for col,x in enumerate([93.3,95.3,97.3]):
 for row,y in enumerate([95.5,97.5,99.5,101.5]):
  net=[['VCC','BAT','GND','3V3'],['P1','P2','P3','P4'],['D3','D2','D1','D0']][col][row]
  ref=f'TP{col*4+row+1}';f=footprint(ref,net,x,y,manual=True);f.SetExcludedFromBOM(True);f.SetFPIDAsString('Carrier:Proto_1.3')
  pad(f,'1',x,y,1.3,1.3,net);text(net,x,y-(.95 if net=='P4' else 1.0),.5)
f=footprint('TP13','D4',94.2,93.5,manual=True);f.SetExcludedFromBOM(True);f.SetFPIDAsString('Carrier:Proto_1.3');pad(f,'1',94.2,93.5,1.3,1.3,'D4');text('D4',95.5,93.6,.5)
text('FireFLY',101,108.6,.8);text('+',100,108.8,.8,k.B_SilkS)
text('CR2032 + OUT',97,106,.6,k.B_SilkS)
# Module underside touch electrode: no carrier copper directly below it.
touch=next(p for p in sourcefs['E1'].Pads());tx,ty=mm(touch.GetPosition().x)+4.85,mm(touch.GetPosition().y)
for layer in [k.F_Cu,k.B_Cu]:
 z=k.ZONE(b);z.SetLayer(layer);z.SetIsRuleArea(True);z.SetDoNotAllowZoneFills(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowPads(False);z.SetDoNotAllowFootprints(False)
 poly=z.Outline();poly.NewOutline()
 for i in range(48):poly.Append(k.FromMM(tx+1.05*math.cos(i*math.pi/24)),k.FromMM(ty+1.05*math.sin(i*math.pi/24)))
 b.Add(z)
# No silkscreen reference clutter on assembled parts; BOM identifies all parts.
# Save local, portable footprint copies for all custom land patterns.
for f in fs.values():
 if f.GetFPID().GetLibNickname()=='Carrier':k.PCB_IO_MGR.FindPlugin(k.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(OUT/'Carrier.pretty'),f)
for f in fs.values():
 for p in f.Pads():
  if not (p.IsOnLayer(k.F_Cu) or p.IsOnLayer(k.B_Cu)):continue
  if p.GetNumber()=='' and f.GetReference()!='H1':continue
  poly=p.GetEffectivePolygon(k.F_Cu if p.IsOnLayer(k.F_Cu) else k.B_Cu);contour=poly.COutline(0)
  polygon=[[mm(contour.CPoint(i).x),mm(contour.CPoint(i).y)] for i in range(contour.PointCount())]
  padsdata.append({'polygon':polygon,'ref':f.GetReference(),'pin':p.GetNumber(),'net':p.GetNetname(),'x':mm(p.GetPosition().x),'y':mm(p.GetPosition().y),'w':mm(p.GetSize().x),'h':mm(p.GetSize().y),'angle':p.GetOrientationDegrees(),'layers':[0 if l==k.F_Cu else 1 for l in [k.F_Cu,k.B_Cu] if p.IsOnLayer(l)],'drill':mm(p.GetDrillSize().x)})
# Explicit rule set suitable for ordinary two-layer manufacture.
pro={'meta':{'version':3,'filename':'FireFLY-CR2032.kicad_pro'},'board':{'design_settings':{'meta':{'version':2},'rules':{'min_clearance':.1,'min_silk_clearance':0,'min_text_height':.5,'min_text_thickness':.08,'min_track_width':.15,'min_via_diameter':.6,'min_through_hole_diameter':.3,'min_via_annular_width':.15,'min_copper_edge_clearance':.25},'rule_severities':{'lib_footprint_issues':'ignore'}}},'net_settings':{'meta':{'version':5},'classes':[{'name':'Default','clearance':.1,'track_width':.2,'via_diameter':.6,'via_drill':.3,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.2,'diff_pair_gap':.25,'diff_pair_via_gap':.25}]}}
(OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Carrier") (type "KiCad") (uri "${KIPRJMOD}/Carrier.pretty") (options "") (descr "FireFLY carrier")))\n')
k.SaveBoard(str(OUT/'FireFLY-CR2032.kicad_pcb'),b)
(OUT/'FireFLY-CR2032.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n')
geo={'outline':list(outline.exterior.coords),'pads':padsdata,'touch_keepout':[tx,ty,1.05],'module_translation':[4.85,0],'body_diameter':20,'eye_hole':2,'eye_center':[88.4,100],'eye_outer_diameter':5.4,'eye_neck_width':4,'thickness':1.6,'battery_holder':'MY-2032-08-R / C964832; replaceable cell','holder_ear_span':24,'usb_shell_channel':[103.4,95.6,113,104.4]}
(REPORT/'geometry.json').write_text(json.dumps(geo,indent=2))
print('Built carrier placement',len(padsdata),'pads',flush=True);os._exit(0)
