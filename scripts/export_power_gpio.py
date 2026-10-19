"""Export the validated PG.4 engineering-prototype fabrication bundle.

Does not replace the ordered boards/panels or submit anything to JLCPCB.
Run with ordinary Python after the KiCad-Python spacing/net checks.
"""
from pathlib import Path
import hashlib, json, subprocess, zipfile

ROOT = Path(__file__).resolve().parents[1]
CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
BOARD = ROOT / 'hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb'
REPORT = ROOT / 'reports/castellated-power-gpio'
OUT = ROOT / 'manufacturing/jlcpcb/power-gpio-prototype'
GERBERS = OUT / 'gerbers'
GERBERS.mkdir(parents=True, exist_ok=True)

def cli(*args):
    subprocess.run([CLI, *map(str, args)], check=True, cwd=ROOT)

cli('pcb', 'drc', '--format', 'json', '-o', REPORT/'drc.json', BOARD)
drc = json.loads((REPORT/'drc.json').read_text())
assert not drc['violations'] and not drc['unconnected_items'], 'Native DRC must pass'
for filename, keys in [
    ('assembly-spacing.json', ['violations', 'drill_violations']),
    ('pad-spacing.json', ['exposed_solder_violations', 'between_component_copper_violations']),
    ('netlist-match.json', ['mismatches']),
]:
    report = json.loads((REPORT/filename).read_text())
    assert all(not report[key] for key in keys), filename

cli('pcb', 'export', 'gerbers', '--layers',
    'F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts',
    '--exclude-refdes', '--exclude-value', '--subtract-soldermask',
    '-o', str(GERBERS)+'/', BOARD)
cli('pcb', 'export', 'drill', '--excellon-separate-th', '-o', str(GERBERS)+'/', BOARD)
(OUT/'README.txt').write_text('''FireFLY PG.4 — engineering-prototype fabrication files

10 x 10 mm overall; two layers; 0.8 mm PCB; top-side components only.
Castellated edge contacts. Standard signal vias: 0.45 mm copper / 0.25 mm drill.
Use the native PCB and schematic in hardware/variants/castellated-power-gpio.
This bundle is a single board, not a replacement for the ordered 2x2/3x3 panels.
The original panel BOM/CPL do NOT match this GPIO-power revision.
R4,R5 gate pull-ups: 1M, 0402WGF1004TCE, JLC Basic C26083.
R6,R7 VBUS divider: 100k, 0402WGF1003TCE, JLC Basic C25741.
Use updated schematic purchasing metadata.
PG.4 internal pin map: USB gate PB12; touch PA0 / ADC0; PB1 unused.
All GPIO assignments are unchanged from PG.3; VBUS sense remains PA6.
Eight castellations share a 2 mm grid. Top lands 1.1 mm, bottom lands
1.2 mm, drilled diameter 0.6 mm. C3 moved inward for edge-pad clearance.

Validation: native KiCad DRC zero violations, zero unconnected items;
ERC zero violations; 87 schematic/PCB pad-net matches. Package/lead gap
>=0.255 mm. Different-component copper land gap >=0.1600 mm. Solderable
areas pass 0.15 mm clearance; TI's mask-defined LDO footprint is unchanged.
No new DRC exceptions. See reports/castellated-power-gpio/spacing-review.txt.

Engineering prototype, not a production release. Manufacturer DFM approval,
USB contact/fit validation, power-control firmware and electrical/USB recovery
bench tests remain required. The LDO discharges its output; firmware must
switch the USB MOSFET off promptly on unplug. No firmware implementation or
hardware validation is implied by these layout/fabrication checks.

No files have been uploaded and no order has been changed.
''')
files = sorted(p for p in GERBERS.iterdir() if p.is_file() and not p.name.startswith('.'))
archive = OUT/'FireFLY-PG4-Gerbers.zip'
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in files:
        z.write(p, p.name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for p in files:
        assert z.read(p.name) == p.read_bytes()
manifest = {
    'source': str(BOARD.relative_to(ROOT)),
    'source_sha256': hashlib.sha256(BOARD.read_bytes()).hexdigest(),
    'files': {str(p.relative_to(OUT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in [*files, archive, OUT/'README.txt']},
}
(REPORT/'fabrication-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
print('Exported and verified', archive)
