FireFLY PG.4 3 x 3 — connector-tip tab PROTOTYPE

Source: hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb
Source SHA-256: 8463a5b9927f07af84c3a3420f8777fbf96667fb701fab700701df6aea995beb
9 identical 10 x 10 mm boards; panel 58 x 48 mm.
Two copper layers, 0.8 mm thick, top-only assembly; 135 placements.
Five-mm outer frame, three-mm internal vertical supports, two-mm routing
clearance. Each unit attaches only at its USB tip; castellated edges are free.
Eight contacts per unit, 2 mm grid; 1.1 mm top / 1.2 mm bottom lands,
0.6 mm plated drills. All source footprints, traces, vias and nets preserved.

TABS
One 5 mm wide tab per unit, five 0.8 mm NPTH holes at 1.25 mm pitch.
The first and fifth hole centers sit on the tab side edges, half on the tab.
The inter-hole material webs are 0.45 mm; assembler review is still required.
The hole row is 0.36 mm outside the nominal tip;
its inner edge enters the tip by 0.04 mm. This shallower inset clears PG.4's
shortened contact lip under the unchanged 0.2 mm hole-clearance rule.
Three 2 mm tooling holes and three 1 mm fiducials on each face, no paste.

FINISHING / REVIEW
Tip-only support requires assembler mechanical review. Support each board
when separating; trim raised tab remnants flush before USB insertion.
Do not trim the contact fingers. Mouse bites are not a finished mating edge.
Native DRC does not establish panel stiffness, depaneling or USB fit.

ASSEMBLY
FireFLY-power-gpio-panel-3x3-Gerbers.zip: fabrication layers and PTH/NPTH drill files.
FireFLY-power-gpio-panel-3x3-assembly.zip: same plus the matched panel BOM/CPL and this README.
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
stack-up, 5 holes per unit, 135 matched BOM/CPL entries, model paths.
Source assembly-spacing checks remain applicable because placement is unchanged.
Reports/previews: reports/power-gpio-panel-3x3/

This is an engineering prototype. GPIO power-control firmware and USB/battery
bench validation remain required; see the source variant README.

REBUILD
KiCad Python: scripts/build_castellated_panels.py --size 3 --variant power-gpio
Ordinary Python: scripts/export_castellated_panels.py --size 3 --variant power-gpio
