FireFLY prototype manufacturing files
FireFLY-9p5-2layer-prototype.zip: actual 9.5 x 9.5 mm board, updated wordmark.
FireFLY-10x10-QUOTE-ONLY.zip: enlarged outline for quoting; not for manufacture.
FireFLY-BOM.csv: 9 part types / 12 fitted components.
FireFLY-CPL.csv: 12 top-side placements. KiCad absolute coordinates in mm, X right/Y up. Part-specific rotations must be checked in the assembly viewer.
Both variants are single boards, not assembly panels. The same BOM/CPL applies to both because component positions are unchanged.
Existing LED land-pattern and USB connector review holds remain unresolved.

Top and bottom FireFLY wordmarks occupy the same connector-base strip.
The enlarged underside wordmark is shifted 0.37 mm along the strip to clear the edge.
Bottom silkscreen and both ZIP variants updated 2026-10-16.

2026-10-16 rounded-outline revision: all four body corners use R0.60 mm arcs.
Six marked connector transitions have nominal R0.10 mm in-plane fillets.
The 9.5 x 9.5 mm envelope and USB contact copper are unchanged.
Q1 moved from (98.35, 103.65) to (98.31, 103.61) mm for edge/paste clearance;
CPL files and both manufacturing ZIP variants updated.
KiCad DRC: 0 violations, 0 unconnected items; independent layout validation passes.
Existing USB and LED review holds remain.

2026-10-16 logo revision: rounded eight-ray website spark added to both
silkscreen layers at (100.65, 97.66) mm. Overall diameter 0.92 mm,
0.12 mm round-ended strokes. Copper, placements and outline unchanged.
KiCad DRC remains 0 violations / 0 unconnected items.

2026-10-16 symmetric LEDs / panel: D1 (96,103.93), D2 (96,96.07) mm,
mirrored about y=100 mm. Q1 (98.22,103.55) mm. One GND via relocated
to (96.73,104.32) mm. LED1 data/power/GND escape rerouted.
Single board and 16-up 58 x 58 mm panel: DRC 0 violations / 0 unconnected.
Gerbers, drills, BOM/CPL, STEP, geometry and website model refreshed.

2026-10-16 smaller panel options:
Current default: panel-3x3/ — 9 boards, 46.5 x 46.5 mm, 108 top placements.
Compact option: panel-2x2/ — 4 boards, 35 x 35 mm, 48 top placements.
Each directory contains its own Gerbers, BOM, CPL and assembly-package ZIP.
Both retain five tangent 0.5 mm mouse-bite holes at 0.8 mm pitch and
3.2 mm tabs. Both pass KiCad DRC: 0 violations / 0 unconnected items.
The previous panel-4x4/ remains available; rebuild it with --size 4.
Side-by-side review only: ../../docs/cad/FireFLY-panel-comparison.kicad_pcb.
Order from the individual panel packages, not the comparison file.

2026-10-16 diode update: D3 = B5819WT / C7502714 (SOD-523).
Existing footprint retained: 0.6 x 0.7 mm pads, 1.4 mm center spacing.
Cathode is pad 1 / VSYS (board VCC); anode is pad 2 / VBUS.
Q1 JLC CPL rotation is 0 degrees; verify orientation in JLC assembly preview.
