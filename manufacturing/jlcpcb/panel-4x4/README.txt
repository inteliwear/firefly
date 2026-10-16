FireFLY 4 x 4 assembly panel — 16 identical boards

Panel: 58 x 58 mm; two copper layers; 0.8 mm nominal thickness.
Boards: 9.5 x 9.5 mm including USB tongue; 2 mm spacing.
Handling frame: 5 mm wide, with 2 mm space to the boards.
Tabs: 3.2 mm wide, on the upper/lower body edges only; no USB contact tabs.
Mouse bites: five 0.5 mm NPTH holes per tab, at 0.8 mm pitch across 3.2 mm.
The first and last hole centers meet the routed tab sides. Hole rows sit
0.25 mm outside the finished board edge: the drill circles are tangent
to the nominal outline. Hole-to-hole material web is 0.3 mm.
Minor breakaway burrs may still need trimming after separation.
Three 2 mm tooling holes; three top and three bottom 1 mm fiducials.
Fiducials are copper features, not fitted components.

FireFLY-panel-4x4-Gerbers.zip: fabrication layers and PTH/NPTH drill files.
FireFLY-panel-4x4-BOM.csv: grouped BOM with unique panel references.
FireFLY-panel-4x4-CPL.csv: 192 top-side placements; absolute coordinates,
X right, Y up. References B0_... through B15_... are left-to-right,
then top-to-bottom. The same rows map to the panel's KiCad footprints.
Do not use the single-board BOM/CPL with this panel's Gerbers.

KiCad DRC: 0 violations / 0 unconnected items.
LED centers on each board are now mirrored: x=96 mm, y=96.07/103.93 mm
in the source board. Q1 and one GND via moved slightly to clear the routing.
Existing USB connector fit/finish and LED land-pattern review holds remain.
This is a prototype panel for fabricator/assembly review, not a released design.

Rebuild from repository root with KiCad Python:
  python3 scripts/build_panel.py --size 4
Then rerun KiCad DRC and export the Gerbers and drills.
The local fp-lib-table and relative model paths require the repository layout.

Manufacturer reference, checked 2026-10-16:
https://jlcpcb.com/capabilities/Capab
JLCPCB specifies 2 mm spacing, 5 mm assembly rails, 0.5–0.8 mm mouse-bite
holes, and a 4 mm minimum tab width. This requested narrower 3.2 mm tab
is an exception and requires JLCPCB panel-handling review.

2026-10-16 diode update: D3 = B5819WT / C7502714 (SOD-523).
Existing footprint retained: 0.6 x 0.7 mm pads, 1.4 mm center spacing.
Cathode is pad 1 / VSYS (board VCC); anode is pad 2 / VBUS.
Q1 JLC CPL rotation is 0 degrees; verify orientation in JLC assembly preview.
