FireFLY tools — current castellated board
=========================================
Run from the repository root. KiCad 10 is required.

KiCad Python on this Mac:
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
KiCad CLI:
/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli

VALIDATE
Using KiCad Python:
  scripts/validate_castellated.py
  scripts/validate_castellated_panel.py --size 2
  scripts/validate_castellated_panel.py --size 3
The first validates the current circuit, contacts, stack-up and paste clearances.
Panel checks compare every replicated pad/net/trace/via, BOM/CPL and model path.
fixtures/connector-baseline.kicad_pcb is a historical regression fixture,
not an alternative board to order.

KiCad DRC input:
  hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb
KiCad ERC input:
  hardware/variants/castellated-10x10/FireFLY-castellated.kicad_sch
Save new review reports separately if preserving the ordered-version snapshot.

PANELS
Using KiCad Python, build_castellated_panels.py --size 2 (or --size 3).
Then use ordinary Python for export_castellated_panels.py with the same size.
These overwrite the current panel and fabrication exports: the Git tag and
manufacturing/ordered-castellated-2026-10-16.json identify the ordered snapshot.
Mechanical support and USB tip finishing still require physical validation.

OTHER EXPORTS
export_web_model.py reads the current castellated PCB and writes the website
GLB. Via holes are omitted only in its temporary presentation copy.
export_print_model.py reads the current PCB and makes a no-overhang printable
STL under hardware/exports/. Requires numpy, trimesh and manifold3d.
package_arduino.py packages the Arduino source and updates the website download.
The website and print exports were not regenerated during repository cleanup.

STUDIO FILM
render_blender.py builds the editable Blender scene and hero animation.
See renders/README.txt for exports and commands. export_web_model.py accepts
--output to export a presentation GLB without changing the website asset.

COMPLETE WALKTHROUGH
prepare_walkthrough.py builds local narration and timing from
walkthrough_chapters.json. render_walkthrough.py renders chapter plates and
two 3D flips; package_walkthrough.py assembles narration, captions and chapters.
See renders/WALKTHROUGH.txt for the complete workflow.

CABLE INSERTION
render_cable.py builds a USB-C cable presentation model around the ordered
FireFLY assembly and renders insertion animation/stills. See
renders/CABLE-RENDER.txt for rendering and encoding commands.

PG.4 GPIO-POWER PANELS
Using KiCad Python:
  scripts/build_castellated_panels.py --size 2 --variant power-gpio
  scripts/build_castellated_panels.py --size 3 --variant power-gpio
Using ordinary Python:
  scripts/export_castellated_panels.py --size 2 --variant power-gpio
  scripts/export_castellated_panels.py --size 3 --variant power-gpio
These produce manufacturing/jlcpcb/power-gpio-panel-2x2 and -3x3,
with native boards, matching schematic-derived BOM/CPL, Gerbers and archives.
Reports live in reports/power-gpio-panel-2x2 and -3x3. Native KiCad CPL
angles for the new Q1/U2 require confirmation in the JLC placement preview.
PG.4 tabs retain five holes but use a 0.04 mm inset for contact clearance.
Omitting --variant still builds the ordered revision, not PG.4.
