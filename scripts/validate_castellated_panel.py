"""Check panel replication, layer-specific rings, mouse bites and assembly files."""
from pathlib import Path
from collections import Counter
import argparse,csv,json,os,hashlib
from panel_profiles import profile, assembly_source, placement_rotation, VARIANTS
import pcbnew as k,wx
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--size',type=int,choices=[2,3],required=True);parser.add_argument('--variant',choices=VARIANTS,default='ordered');args=parser.parse_args();n=args.size;variant=args.variant;cfg=profile(variant,n)
app=wx.AppConsole()
base=cfg['source']
out=cfg['out'];name=cfg['name']
b=k.LoadBoard(str(out/f'{name}.kicad_pcb'));s=k.LoadBoard(str(base))
meta=json.loads((cfg['report']/'geometry.json').read_text())
assert meta['source_sha256']==hashlib.sha256(base.read_bytes()).hexdigest()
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
  x,y=xy(pad.GetPosition());assert abs(x-u['x']-10-cfg['tip_row_offset_mm'])<1e-5
  assert abs(y-u['y']-(cfg['mouse_bite_first_y_mm']+cfg['mouse_bite_pitch_mm']*j))<1e-5
  # Drill inner edge enters the nominal tip by the documented inset.
  assert abs((u['x']+10)-(x-.4)-meta['tip_scallop_depth_mm'])<1e-5
if variant=='power-gpio':
 assert cfg['mouse_bite_first_y_mm']==2.5
 assert cfg['mouse_bite_first_y_mm']+4*cfg['mouse_bite_pitch_mm']==7.5
assert sum(ref.startswith('MB') for ref in fs)==5*n*n
cpl=list(csv.DictReader((out/f'{name}-CPL.csv').open()))
bom=list(csv.DictReader((out/f'{name}-BOM.csv').open()))
refs=[r for row in bom for r in row['Designator'].split(',')]
assert len(cpl)==len(set(refs))==len(refs)==cfg['placements_per_unit']*n*n
assert {r['Designator'] for r in cpl}==set(refs)
for row in cpl:
 f=fs[row['Designator']];assert f.GetLayer()==k.F_Cu
 assert abs(float(row['Mid X'])-k.ToMM(f.GetPosition().x))<1e-5
 assert abs(float(row['Mid Y'])+k.ToMM(f.GetPosition().y))<1e-5
 if variant=='ordered' and row['Designator'].endswith('_Q1'):assert float(row['Rotation'])==0
 if variant=='power-gpio':
  lcsc='C845587' if row['Designator'].endswith('_Q1') else None
  assert abs(float(row['Rotation'])-placement_rotation(variant,f,lcsc))<1e-6
 for model in f.Models():
  path=Path(model.m_Filename.replace('${KIPRJMOD}',str(out)).replace('${KICAD10_3DMODEL_DIR}',os.environ.get('KICAD10_3DMODEL_DIR','/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels')))
  assert path.exists(),path
# Verify each BOM part against the current source, including multi-unit Q1.
source_bom,_=assembly_source(variant,s)
expected={f'B{i}_{ref}':row['LCSC Part #'] for row in source_bom for ref in row['Designator'].split(',') for i in range(n*n)}
actual={ref:row['LCSC Part #'] for row in bom for ref in row['Designator'].split(',')}
assert actual==expected
report=(f"PASS: {n*n} exact circuit copies; unchanged contacts and pad rings; "
        f"0.8 mm / two layers; {5*n*n} mouse bites inset {meta['tip_scallop_depth_mm']:.2f} mm; "
        f"{cfg['placements_per_unit']*n*n} top placements; BOM/CPL match source; all 3D models found. "
        "CPL rotations checked, including C845587 Q1 native angle minus 90 degrees; verify the upload preview. "
        "Mechanical handling and finished USB tip fit require fabrication review.\n")
print(report,end="",flush=True);os._exit(0)
