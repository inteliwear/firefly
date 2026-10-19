FireFLY PG.4 — engineering-prototype fabrication files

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
