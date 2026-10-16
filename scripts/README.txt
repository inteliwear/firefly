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
