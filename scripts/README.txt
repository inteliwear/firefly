Run these checks from the repository root (KiCad 10 required):

kicad-cli pcb drc --format json -o reports/drc.json hardware/FireFLY.kicad_pcb
kicad-cli sch erc --format json -o reports/schematic-erc.json hardware/FireFLY.kicad_sch
kicad-cli sch export netlist --format kicadxml -o reports/schematic-netlist.xml hardware/FireFLY.kicad_sch

Then run scripts/validate_final.py with KiCad's Python interpreter.
On macOS the bundled interpreter is:
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
The CLI is /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli.

validate_final.py checks nets, layers, thickness, vias, assembly side and USB
contacts against fixtures/connector-baseline.kicad_pcb (a historical baseline,
not an alternate active design).

refresh_geometry.py updates hardware/data/geometry.json from the current PCB.
build_readable_schematic.py regenerates the native schematic and symbol library;
it saves the first previous schematic under hardware/.history/.
build_visual_guide.py generates docs/pdf/FireFLY-visual-guide.pdf using ReportLab.
Generator scripts overwrite their outputs; run only when regeneration is intended.

WEB 3D MODEL
python3 scripts/export_web_model.py
Exports the active board to website/dist/assets/FireFLY.glb using KiCad 10.
Restores custom STEP component colors from matching local WRL models.
The website hosts model-viewer 4.4.0 locally with its Apache-2.0 license.
The web export omits via holes in a temporary presentation copy only.
The active PCB and manufacturing files keep all vias.

Rounded-outline regression fixture: fixtures/rounded-outline.json.
USB contact dimensions still compare against the historical connector fixture.

CASTELLATED TIP-TAB PANELS
Using KiCad bundled Python, run build_castellated_panels.py --size 2
or --size 3. Then run export_castellated_panels.py with the same --size
using ordinary Python. The export checks DRC and circuit replication,
then creates the matched Gerber and assembly ZIPs.
validate_castellated_panel.py (KiCad Python) checks routing, pads, nets,
mouse-bite geometry, BOM/CPL and model paths. Mechanical handling and
USB tip finishing still require manufacturer review; see panel README.
