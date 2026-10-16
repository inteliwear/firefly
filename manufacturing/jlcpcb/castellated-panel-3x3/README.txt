FireFLY castellated 3 x 3 — connector-tip tab PROTOTYPE

9 identical current 10 x 10 mm boards; panel 58 x 48 mm.
Two copper layers, 0.8 mm thick, top-only assembly; 108 placements.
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
FireFLY-castellated-panel-3x3-Gerbers.zip — fabrication layers plus separate PTH/NPTH drills.
FireFLY-castellated-panel-3x3-assembly.zip — same layers plus matched panel BOM/CPL and this note.
Use the panel BOM/CPL, not the single-board assembly files.
Unit B0 starts at the upper left; numbering runs left-to-right then downward.
CPL coordinates are absolute mm, X right / Y up; all components are on top.
Q1 uses the existing JLC-specific 0 degree rotation correction.
Diode D3: B5819WT / C7502714. Confirm parts and placement at order review.

CHECKS
DRC: zero violations and zero unconnected items.
Replication check: all tracks/vias/nets/pads match the current single board;
BOM/CPL contain exactly 108 unique components; all 3D model paths resolve.
Checks and preview: reports/castellated-panel-3x3/ in the repository.

REBUILD (using KiCad's bundled Python for the first command)
python3 scripts/build_castellated_panels.py --size 3
python3 scripts/export_castellated_panels.py --size 3

Manufacturer references checked 2026-10-16:
https://jlcpcb.com/capabilities/pcb-
JLCPCB lists 5 mm minimum mouse-bite tab width, 0.5–0.8 mm holes,
0.2–0.3 mm inter-hole webs, 2 mm spacing and 5 mm SMT handling rails.
These dimensional checks do not constitute acceptance of tip-only support.
https://jlcpcb.com/help/article/panelizing-your-pcb-for-assembly
