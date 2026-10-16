"""Check panel replication, layer-specific rings, mouse bites and assembly files."""
from pathlib import Path
from collections import Counter
import argparse,csv,json,os
import pcbnew as k,wx
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--size',type=int,choices=[2,3],required=True);n=parser.parse_args().size
app=wx.AppConsole()
base=ROOT/'hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb'
out=ROOT/f'manufacturing/jlcpcb/castellated-panel-{n}x{n}';name=f'FireFLY-castellated-panel-{n}x{n}'
b=k.LoadBoard(str(out/f'{name}.kicad_pcb'));s=k.LoadBoard(str(base))
meta=json.loads((ROOT/f'reports/castellated-panel-{n}x{n}/geometry.json').read_text())
fs={f.GetReference():f for f in b.GetFootprints()};sf={f.GetReference():f for f in s.GetFootprints()}
def xy(p,dx=0,dy=0):return (round(k.ToMM(p.x)-dx,5),round(k.ToMM(p.y)-dy,5))
def tracks(board,prefix='',dx=0,dy=0):
 result=[]
 for t in board.GetTracks():
  if prefix and not t.GetNetname().startswith(prefix):continue
  drill=t.GetDrillValue() if t.GetClass()=='PCB_VIA' else 0
  result.append((t.GetClass(),t.GetNetname()[len(prefix):],t.GetLayer(),tuple(sorted([xy(t.GetStart(),dx,dy),xy(t.GetEnd(),dx,dy)])),(t.GetWidth(k.F_Cu) if t.GetClass()=='PCB_VIA' else t.GetWidth()),drill))
 return Counter(result)
assert b.GetCopperLayerCount()==2 and abs(k.ToMM(b.GetDesignSettings().GetBoardThickness())-.8)<1e-6
assert len(list(b.GetTracks()))==n*n*len(list(s.GetTracks()))
assert len(list(b.Zones()))==n*n*len(list(s.Zones()))
for u in meta['units']:
 prefix=f'B{u["index"]}_';dx,dy=u['dx'],u['dy']
 assert tracks(b,prefix,dx,dy)==tracks(s),f'Trace/via mismatch {prefix}'
 for ref,f in sf.items():
  pf=fs[prefix+ref];assert xy(pf.GetPosition(),dx,dy)==xy(f.GetPosition())
  assert pf.GetLayer()==f.GetLayer() and abs(pf.GetOrientationDegrees()-f.GetOrientationDegrees())<1e-6
  a=list(f.Pads());c=list(pf.Pads());assert len(a)==len(c)
  for a,c in zip(a,c):
   assert a.GetNumber()==c.GetNumber() and xy(a.GetPosition())==xy(c.GetPosition(),dx,dy)
   assert c.GetNetname()==(prefix+a.GetNetname() if a.GetNetname() else '')
   assert a.GetDrillSize()==c.GetDrillSize() and a.GetLayerSet().FmtBin()==c.GetLayerSet().FmtBin()
   for layer in [k.F_Cu,k.B_Cu]:assert a.GetSize(layer)==c.GetSize(layer)
 for j in range(5):
  pad=list(fs[f'MB{u["index"]}_{j+1}'].Pads())[0]
  assert pad.GetAttribute()==k.PAD_ATTRIB_NPTH
  assert abs(k.ToMM(pad.GetDrillSize().x)-.8)<1e-6
  x,y=xy(pad.GetPosition());assert abs(x-u['x']-10.25)<1e-5
  assert abs(y-u['y']-(2.9+1.05*j))<1e-5
  # Drill inner edge enters the nominal tip by exactly 0.15 mm.
  assert abs((u['x']+10)-(x-.4)-.15)<1e-5
assert sum(ref.startswith('MB') for ref in fs)==5*n*n
cpl=list(csv.DictReader((out/f'{name}-CPL.csv').open()))
bom=list(csv.DictReader((out/f'{name}-BOM.csv').open()))
refs=[r for row in bom for r in row['Designator'].split(',')]
assert len(cpl)==len(set(refs))==len(refs)==12*n*n
assert {r['Designator'] for r in cpl}==set(refs)
for row in cpl:
 f=fs[row['Designator']];assert f.GetLayer()==k.F_Cu
 assert abs(float(row['Mid X'])-k.ToMM(f.GetPosition().x))<1e-5
 assert abs(float(row['Mid Y'])+k.ToMM(f.GetPosition().y))<1e-5
 if row['Designator'].endswith('_Q1'):assert float(row['Rotation'])==0
 for model in f.Models():
  path=Path(model.m_Filename.replace('${KIPRJMOD}',str(out)))
  assert path.exists(),path
report=f'PASS: {n*n} exact circuit copies, unchanged contacts and both pad-ring sizes, 0.8 mm / two layers, {5*n*n} NPTH mouse bites inset 0.15 mm into tips, {12*n*n} top placements, BOM/CPL match, Q1 rotation corrected, all 3D models found. Mechanical handling and finished USB tip fit still require fabrication review.\n'
print(report,flush=True);os._exit(0)
