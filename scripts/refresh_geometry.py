from pathlib import Path
import json,pcbnew as k,wx
app=wx.App(False);ROOT=Path(__file__).resolve().parent.parent;P=ROOT/'hardware';b=k.LoadBoard(str(P/'FireFLY.kicad_pcb'));d=json.loads((P/'data/geometry.json').read_text());d['pads']=[];d['footprints']=[];d['pads_edge']=[]
for f in b.GetFootprints():
 ref=f.GetReference();x,y=k.ToMM(f.GetPosition().x)-100,k.ToMM(f.GetPosition().y)-100
 d['footprints'].append({'ref':ref,'value':f.GetValue(),'x':x,'y':y,'rotation':f.GetOrientationDegrees(),'side':'top' if f.GetLayer()==k.F_Cu else 'bottom'})
 for p in f.Pads():
  if not p.GetNumber() or not p.GetNetname():continue
  w,h=k.ToMM(p.GetSize().x),k.ToMM(p.GetSize().y)
  if round(p.GetOrientationDegrees())%180==90:w,h=h,w
  d['pads'].append({'ref':ref,'pin':p.GetNumber(),'net':p.GetNetname(),'x':k.ToMM(p.GetPosition().x)-100,'y':k.ToMM(p.GetPosition().y)-100,'w':w,'h':h,'layers':[i for i,l in enumerate([k.F_Cu,k.B_Cu]) if p.IsOnLayer(l)]})
 if ref.startswith('TP'):d['pads_edge'].append({'ref':ref,'name':f.GetValue(),'x':x,'y':y})
d['board_thickness']=k.ToMM(b.GetDesignSettings().GetBoardThickness());d['copper_layers']=b.GetCopperLayerCount();(P/'data/geometry.json').write_text(json.dumps(d,indent=2))
