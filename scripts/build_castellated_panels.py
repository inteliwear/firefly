"""Build tip-tab FireFLY prototype panels with KiCad's bundled Python.

The single board is unchanged. Each board is cantilevered from one 5 mm
connector-tip tab; the finished tip MUST be trimmed smooth after separation.
This arrangement requires the assembler's mechanical handling review.
"""
from pathlib import Path
import argparse,csv,hashlib,json,os
import pcbnew as k,wx
from kikit.panelize import Panel,Origin
from shapely.geometry import box

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb'

def mm(v):return k.FromMM(v)
def point(x,y):return k.VECTOR2I(mm(x),mm(y))
def rect(x0,y0,x1,y1):return box(mm(x0),mm(y0),mm(x1),mm(y1))

def build(n):
 name=f'FireFLY-castellated-panel-{n}x{n}'
 out=ROOT/f'manufacturing/jlcpcb/castellated-panel-{n}x{n}';out.mkdir(parents=True,exist_ok=True)
 path=out/f'{name}.kicad_pcb'
 report=ROOT/f'reports/castellated-panel-{n}x{n}';report.mkdir(parents=True,exist_ok=True)
 source=k.LoadBoard(str(SOURCE))
 # 5 mm frame; 2 mm routed clearance; 3 mm vertical backbones.
 width=14+10*n+7*(n-1);height=14+10*n+2*(n-1)
 panel=Panel(str(path))
 panel.inheritDesignSettings(source);panel.inheritCopperLayers(source)
 panel.inheritEnabledLayers(source);panel.inheritLayerNames(source)
 sourcearea=k.BOX2I(point(94.45,95),point(10,10))
 units=[]
 for row in range(n):
  for col in range(n):
   x,y=7+17*col,7+12*row
   panel.appendBoard(SOURCE,point(x,y),sourceArea=sourcearea,origin=Origin.TopLeft,
       tolerance=mm(1),bufferOutline=0,refRenamer=lambda i,r:f'B{i}_{r}',
       netRenamer=lambda i,r:f'B{i}_{r}',interpretAnnotations=False)
   units.append(dict(index=row*n+col,x=x,y=y,dx=x-94.45,dy=y-95))
 # Join columns to top/bottom rails through 3 mm backbones. Last column
 # joins directly to the outer right rail.
 frame=rect(0,0,width,height).difference(rect(5,5,width-5,height-5))
 panel.appendSubstrate(frame)
 for col in range(n-1):
  x=7+17*col+12;panel.appendSubstrate(rect(x,5,x+3,height-5))
 for u in units:
  x,y=u['x'],u['y']
  panel.appendSubstrate(rect(x+9.999,y+2.5,x+12.001,y+7.5))
  # Five 0.8 mm drills, 1.05 mm pitch: 0.25 mm material webs.
  # Shift the row 0.15 mm inward: 0.8 mm drills enter the nominal
  # tip by 0.15 mm, leaving shallow scallops after separation.
  for j in range(5):
   panel.addNPTHole(point(x+10.25,y+2.9+1.05*j),mm(.8),
       ref=f'MB{u["index"]}_{j+1}',excludedFromPos=True,solderMaskMargin=0)
 for i,(x,y) in enumerate([(2.5,7),(width-7,2.5),(2.5,height-7)]):
  panel.addNPTHole(point(x,y),mm(2),ref=f'TOOL{i+1}',excludedFromPos=True)
 for i,(x,y) in enumerate([(3.85,3.85),(width-3.85,3.85),(3.85,height-3.85)]):
  for bottom in [False,True]:
   panel.addFiducial(point(x,y),mm(1),mm(2),bottom=bottom,ref=f'FID{"B" if bottom else "F"}{i+1}')
 for f in panel.board.GetFootprints():
  if not f.GetReference().startswith('B'):
   f.SetFPIDAsString('');f.SetExcludedFromBOM(True);f.SetExcludedFromPosFiles(True)
 panel.addText(f'FireFLY {n} x {n}',point(width/2,2.5),width=mm(1),height=mm(1),thickness=mm(.15))
 panel.addText('TRIM USB TIPS SMOOTH',point(width/2,height-2.5),width=mm(.8),height=mm(1),thickness=mm(.15))
 title=k.TITLE_BLOCK();title.SetTitle(f'FireFLY castellated {n} x {n} - tip-tab prototype')
 panel.setTitleBlock(title)
 panel.save(reconstructArcs=True,refillAllZones=True,edgeWidth=mm(.05))
 path.write_text(path.read_text().replace('${KIPRJMOD}/../../models/', '${KIPRJMOD}/../../../hardware/models/'))
 (out/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Tiny") (type "KiCad") (uri "${KIPRJMOD}/../../../hardware/Tiny.pretty") (options "") (descr "")) (lib (name "FireFLY") (type "KiCad") (uri "${KIPRJMOD}/../../../hardware/variants/castellated-10x10/FireFLY.pretty") (options "") (descr "")))\n')
 # Preserve the source's constraints without adding panel-specific exclusions.
 settings=json.loads(SOURCE.with_suffix('.kicad_pro').read_text())
 path.with_suffix('.kicad_pro').write_text(json.dumps(settings,indent=2)+'\n')
 metadata={'source':str(SOURCE.relative_to(ROOT)),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'size':[n,n],'panel_mm':[width,height],'unit_mm':[10,10],'tab_width_mm':5,'mouse_bite_drill_mm':.8,'mouse_bite_pitch_mm':1.05,'mouse_bites_per_unit':5,'tip_row_offset_mm':.25,'tip_scallop_depth_mm':.15,'units':units}
 (report/'geometry.json').write_text(json.dumps(metadata,indent=2)+'\n')
 # Use current single-board assembly data and native panel placement positions.
 b=k.LoadBoard(str(path));fs={f.GetReference():f for f in b.GetFootprints()}
 base=ROOT/'manufacturing/jlcpcb/castellated-10x10'
 cpl=list(csv.DictReader((base/'FireFLY-castellated-CPL.csv').open()))
 rows=[]
 for u in units:
  for r in cpl:
   r=dict(r);r['Designator']=f'B{u["index"]}_{r["Designator"]}';f=fs[r['Designator']]
   r['Mid X']=f'{k.ToMM(f.GetPosition().x):.6f}';r['Mid Y']=f'{-k.ToMM(f.GetPosition().y):.6f}'
   rows.append(r)
 assert len(rows)==12*n*n
 with (out/f'{name}-CPL.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(cpl[0]),quoting=csv.QUOTE_ALL);w.writeheader();w.writerows(rows)
 bom=list(csv.DictReader((base/'FireFLY-castellated-BOM.csv').open()))
 for r in bom:r['Designator']=','.join(f'B{i}_{ref}' for i in range(n*n) for ref in r['Designator'].split(','))
 with (out/f'{name}-BOM.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(bom[0]),quoting=csv.QUOTE_ALL);w.writeheader();w.writerows(bom)
 print(f'Built {path}: {width} x {height} mm, {len(rows)} placements',flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--size',type=int,choices=[2,3],required=True);args=parser.parse_args()
 app=wx.AppConsole();build(args.size);os._exit(0)
