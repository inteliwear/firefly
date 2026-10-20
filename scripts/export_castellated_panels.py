"""DRC-check, export and package the current 2x2 and 3x3 tip-tab panels."""
from pathlib import Path
import argparse,hashlib,json,subprocess,zipfile
from panel_profiles import profile, VARIANTS
ROOT=Path(__file__).resolve().parents[1]
CLI='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
PYTHON='/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3'
parser=argparse.ArgumentParser();parser.add_argument('--size',type=int,choices=[2,3],required=True);parser.add_argument('--variant',choices=VARIANTS,default='ordered');args=parser.parse_args();n=args.size;variant=args.variant;cfg=profile(variant,n)
out=cfg['out'];report=cfg['report']
name=cfg['name'];board=out/f'{name}.kicad_pcb';gerbers=out/'gerbers';gerbers.mkdir(exist_ok=True)
def cli(*args):subprocess.run([CLI,*map(str,args)],check=True,cwd=ROOT)
cli('pcb','drc','--refill-zones','--save-board','--format','json','-o',report/'drc.json',board)
drc=json.loads((report/'drc.json').read_text());assert not drc['violations'] and not drc['unconnected_items'], 'Resolve panel DRC before packaging'
cli('pcb','drc','-o',report/'drc.txt',board)
with (report/'validation.txt').open('w') as f:
 subprocess.run([PYTHON,str(ROOT/'scripts/validate_castellated_panel.py'),'--size',str(n),'--variant',variant],stdout=f,check=True,cwd=ROOT)
cli('pcb','export','gerbers','--layers','F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts','--exclude-refdes','--exclude-value','--subtract-soldermask','-o',str(gerbers)+'/',board)
cli('pcb','export','drill','--excellon-separate-th','-o',str(gerbers)+'/',board)
meta=json.loads((report/'geometry.json').read_text());w,h=meta['panel_mm']
readme=f'''FireFLY castellated {n} x {n} — connector-tip tab PROTOTYPE

{n*n} identical current 10 x 10 mm boards; panel {w} x {h} mm.
Two copper layers, 0.8 mm thick, top-only assembly; {12*n*n} placements.
Five-mm outer handling frame, three-mm internal vertical supports,
two-mm routing gaps. Each board attaches ONLY at its USB insertion tip.
The castellated edges are free. Board circuits/contact geometry are unchanged.
Bottom contact copper is 1.4 mm diameter; top remains 1.1 mm; drill 0.6 mm.

TAB GEOMETRY
One 5 mm wide tab per unit, with five 0.8 mm NPTH mouse-bite holes at
1.05 mm pitch (0.25 mm material webs). The hole row is 0.25 mm outside
the nominal USB tip, moved 0.15 mm inward from the tangent arrangement.
The drills enter the nominal tip by 0.15 mm, leaving shallow scallops.
Three 2 mm tooling holes; three 1 mm fiducials per face, no paste.

IMPORTANT FINISHING / ASSEMBLY REVIEW
This is a single-ended, cantilevered prototype panel. KiCad DRC cannot
validate stiffness during printing, placement, reflow or depaneling.
Ask JLCPCB to approve the tab/support arrangement before fabrication.
Support each unit during separation. Cut/trim and dress the USB tip
flush with the nominal outline, removing raised breakaway remnants and
debris before insertion. The 0.15 mm recesses remain; do not shorten the
whole tip to remove them. Do not shorten the contact fingers or damage their finish.
Mouse bites do NOT produce a finished USB mating edge. For production,
prefer fabricator-controlled routing/fixture depaneling of this tip.
Existing USB contact/fit and LED-land-pattern validation holds still apply.

FILES
{name}-Gerbers.zip — fabrication layers plus separate PTH/NPTH drills.
{name}-assembly.zip — same layers plus matched panel BOM/CPL and this note.
Use the panel BOM/CPL, not the single-board assembly files.
Unit B0 starts at the upper left; numbering runs left-to-right then downward.
CPL coordinates are absolute mm, X right / Y up; all components are on top.
Q1 uses the existing JLC-specific 0 degree rotation correction.
Diode D3: B5819WT / C7502714. Confirm parts and placement at order review.

CHECKS
DRC: zero violations and zero unconnected items.
Replication check: all tracks/vias/nets/pads match the current single board;
BOM/CPL contain exactly {12*n*n} unique components; all 3D model paths resolve.
Checks and preview: reports/castellated-panel-{n}x{n}/ in the repository.

REBUILD (using KiCad's bundled Python for the first command)
python3 scripts/build_castellated_panels.py --size {n}
python3 scripts/export_castellated_panels.py --size {n}

Manufacturer references checked 2026-10-16:
https://jlcpcb.com/capabilities/pcb-
JLCPCB lists 5 mm minimum mouse-bite tab width, 0.5–0.8 mm holes,
0.2–0.3 mm inter-hole webs, 2 mm spacing and 5 mm SMT handling rails.
These dimensional checks do not constitute acceptance of tip-only support.
https://jlcpcb.com/help/article/panelizing-your-pcb-for-assembly
'''
if variant=='power-gpio':
 readme=f'''FireFLY PG.4 {n} x {n} — connector-tip tab PROTOTYPE

Source: {meta['source']}
Source SHA-256: {meta['source_sha256']}
{n*n} identical 10 x 10 mm boards; panel {w} x {h} mm.
Two copper layers, 0.8 mm thick, top-only assembly; {15*n*n} placements.
Five-mm outer frame, three-mm internal vertical supports, two-mm routing
clearance. Each unit attaches only at its USB tip; castellated edges are free.
Eight contacts per unit, 2 mm grid; 1.1 mm top / 1.2 mm bottom lands,
0.6 mm plated drills. All source footprints, traces, vias and nets preserved.

TABS
One 5 mm wide tab per unit, five 0.8 mm NPTH holes at 1.25 mm pitch.
The first and fifth hole centers sit on the tab side edges, half on the tab.
The inter-hole material webs are 0.45 mm; assembler review is still required.
The hole row is {meta['tip_row_offset_mm']:.2f} mm outside the nominal tip;
its inner edge enters the tip by {meta['tip_scallop_depth_mm']:.2f} mm. This shallower inset clears PG.4's
shortened contact lip under the unchanged 0.2 mm hole-clearance rule.
Three 2 mm tooling holes and three 1 mm fiducials on each face, no paste.

FINISHING / REVIEW
Tip-only support requires assembler mechanical review. Support each board
when separating; trim raised tab remnants flush before USB insertion.
Do not trim the contact fingers. Mouse bites are not a finished mating edge.
Native DRC does not establish panel stiffness, depaneling or USB fit.

ASSEMBLY
{name}-Gerbers.zip: fabrication layers and PTH/NPTH drill files.
{name}-assembly.zip: same plus the matched panel BOM/CPL and this README.
B0 is upper left; numbering proceeds left-to-right then downward.
CPL is absolute mm, X right / Y up, top face. Q1 HSSK8811 / C845587
uses native KiCad angle minus 90 degrees: current CPL rotation 90 degrees.
This aligns all six numbered pins with the JLC/EasyEDA footprint.
With USB to the right, pin 1 is the lower-right Q1 lead. All other CPL
angles are unchanged. U2 is TLV71333PDQNR / C2867340. Verify pin 1 and
polarity in the JLC assembly preview, especially Q1/U2 and both LEDs.
BOM part numbers come from the current schematic. Stock is not rechecked.
No order is placed or changed by this export.

VALIDATION
Native KiCad DRC: zero violations and zero unconnected items after refill.
Independent check: exact circuit replication, pad rings/drills, 0.8 mm
stack-up, 5 holes per unit, {15*n*n} matched BOM/CPL entries, model paths.
Source assembly-spacing checks remain applicable because placement is unchanged.
Reports/previews: reports/power-gpio-panel-{n}x{n}/

This is an engineering prototype. GPIO power-control firmware and USB/battery
bench validation remain required; see the source variant README.

REBUILD
KiCad Python: scripts/build_castellated_panels.py --size {n} --variant power-gpio
Ordinary Python: scripts/export_castellated_panels.py --size {n} --variant power-gpio
'''
(out/'README.txt').write_text(readme)
files=sorted(f for f in gerbers.iterdir() if f.is_file() and not f.name.startswith('.'))
for kind in ['Gerbers','assembly']:
 zip_path=out/f'{name}-{kind}.zip'
 with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
  for f in files:z.write(f,f.name if kind=='Gerbers' else 'gerbers/'+f.name)
  if kind=='assembly':
   for leaf in [f'{name}-BOM.csv',f'{name}-CPL.csv','README.txt']:z.write(out/leaf,leaf)
 with zipfile.ZipFile(zip_path) as z:
  assert z.testzip() is None
  for leaf in z.namelist():assert z.read(leaf)==((gerbers/leaf) if kind=='Gerbers' else (out/leaf)).read_bytes()
manifest={str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.rglob('*')) if f.is_file() and not f.name.startswith('.') and f.suffix not in ['.kicad_prl','.lck']}
(report/'manufacturing-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(f'Exported and verified {n} x {n} panel archives.')
