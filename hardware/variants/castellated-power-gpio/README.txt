FireFLY PG — GPIO-assisted power prototype
2026-10-19

STATUS: PG.4 PCB layout finalized; engineering prototype, not production release.
Validation: 0 native KiCad DRC violations, 0 unrouted connections,
0 ERC violations, and 87 schematic/PCB pad-net matches. No courtyard
overlaps remain and no new DRC exclusions were added.

Maximum package/lead envelopes have >=0.255 mm separation at nominal
placement. Different-component copper lands have >=0.1600 mm separation;
exposed solder areas pass 0.15 mm clearance. U2 retains TI's mask-defined
land pattern: its ~0.120 mm copper gap is partly under solder mask, while
the exposed solder gap is ~0.220 mm. It is not a waived clearance error.

Manufacturer DFM acceptance and runtime power/USB tests remain outstanding.
JLC's published QFN-neighbor recommendations are more conservative than
the >=0.20 mm requested in the original order-review email. This layout
meets that requested package/lead target; it does not establish assembler
acceptance of every package. See reports/castellated-power-gpio/spacing-review.txt.
The ordered castellated revision is preserved at Git tag
castellated-pre-cleanup-2026-10-16. No ordered manufacturing files have
been replaced or uploaded by this revision.

PAD GRID (PG.4)
All eight castellated drill centers share a 2.00 mm grid, with origin
(94.45, 95.00) mm in KiCad. D3/D2/D1/D0 centers are at y=97/99/101/103
mm on x=94.45 mm. The top and bottom pairs are at x=96.45/98.45 mm,
y=95/105 mm. Symmetric 2 mm end margins along the four-pad edge.
Top lands remain 1.10 mm. Bottom lands are now 1.20 mm (previously
1.40 mm), preserving 0.30 mm bottom annular rings around 0.60 mm drills.
C3 moved 0.40 mm inward and 0.02 mm upward to clear D0. Labels and the
battery icon follow the pad shifts. All GPIO assignments remain as PG.3.
The 10 x 10 mm outline, USB contacts, LED positions and thickness stay fixed.

ROUTING CLEANUP (2026-10-19)
Removed unnecessary stair-step bends: 826 track segments become 385;
total track length decreases from 153.187 to 151.431 mm. All component
positions/orientations, all 40 vias, pad centers, net assignments and the
outline are unchanged. Constrained paths retain their existing bends.
E1 changes from a 1.50 mm circle to a 1.50 x 1.70 mm covered copper
capsule at the same center (about 17% more electrode area), with a larger
silkscreen touch marker. Local traces clear the enlarged electrode.
See reports/castellated-power-gpio/cleanup for top/bottom before-and-after
comparisons and validation.json. DRC/ERC and pad-net checks pass.

SECOND CLEANUP / SILK ALIGNMENT (2026-10-19)
Further straightening reduces 385 segments to 372, with all components,
vias, pads and the outline fixed. Native DRC and connectivity pass.
All eight pin labels use the same 0.36 x 0.70 mm font and 0.09 mm stroke.
The initial ink centers aligned with their pads; the final polish below
adds small offsets to avoid drill openings while retaining rows/columns.
The original silk placement accepted small via clips; the final polish
below supersedes that compromise and removes every text/drill overlap. The project minimum text height is now 0.70 mm;
minimum stroke remains 0.08 mm. Both wordmarks use matching sizes.
See reports/castellated-power-gpio/silkscreen-cleanup for comparisons and
silkscreen-clearance.json for individual label overlap and alignment.

FINAL SENSE / SILK POLISH (2026-10-19)
VBUS_SENSE is shortened from 15.148 to 13.245 mm. Its bottom route changes
from 107 segments to 12, with zero segments shorter than 0.06 mm (was 60).
An implicit T-junction was made explicit before smoothing; connectivity is
preserved. The board now has 269 track segments. No footprints, vias,
contact geometry, outline, GPIO assignments or touch geometry changed.

All text strokes clear via drill openings by >=0.05 mm; some strokes still
extend above tented copper annuli. Small label offsets preserve a shared
side column and shared top/bottom rows; D3 is offset 0.60 mm vertically,
D2 0.175 mm, and D4 0.35 mm sideways. The tiny battery icon is removed.
The 0.70 mm pin-label height / 0.09 mm stroke remains an intentional compact
print compromise, below the 1.0 / 0.15 mm legibility guideline cited in the
review. It is not a claim of guideline compliance or print-quality assurance.
The front wordmark and VCC clear the drills in their actual stroke geometry.
See final-polish/ and silkscreen-clearance.json under the variant reports.
Native DRC, spacing and 87 schematic-to-board pad-net matches pass.

PLACEMENT UPDATE
Q1 moved 0.75 mm inward; U2 moved 0.99 mm inward and 0.465 mm toward
the centerline. Nearest package-to-castellation-copper gaps are 0.605 mm
and 1.089 mm respectively. Rearranged passives and rebuilt routing;
external D0-D4 assignments, edge contacts and LEDs are unchanged.

R5 has moved beside the LDO, with 0.280 mm minimum body-to-castellation
copper clearance. R6 shifts 0.10 mm to make room. To route this layout,
USB gate control moves from PA0 to PB12, touch moves from PB1 to PA0,
and PB1 becomes unused. The prototype firmware pin map must match this.

POWER CIRCUIT
USB VBUS -> TLV71333PDQNR -> USB_3V3 -> HSSK8811 channel 1 -> VSYS
BAT input                          -> HSSK8811 channel 2 -> VSYS
MOSFET drains face the inputs; sources connect to VSYS. The body diodes
provide passive startup. Each gate has a 1M pull-up to VSYS. Driving a
gate LOW bypasses its diode. Reset/high impedance leaves both channels off.
The LDO is output-capacitor-free stable; input and MCU bypass capacitors
remain. Its active output discharge is isolated only while the USB MOSFET
is off. Its output is not inherently reverse-current protected.

PARTS
Q1 HSSK8811 / JLC C845587 / SOT-363 / Extended / Economic assembly
U2 TLV71333PDQNR / JLC C2867340 / X2SON-4, 1 x 1 mm / Extended / Economic
R1,R2 USB CC: 5.1k 0402 / Basic C25905
R3 boot pull-up: 4.7k 0402 / Basic C25900
R4,R5 gate pull-ups: 1M 0402 / Basic C26083
R6,R7 VBUS divider: 100k 0402 / Basic C25741
C1,C3 1uF 25V 0402 / C52923
JLC price and stock observations are in reports/castellated-power-gpio/
parts-check.json. Prices exclude feeder/setup, placement, loss and shipping.
HSSK8811's maximum body/lead envelope occupies approximately 40% less area
than KY6801, at about $0.0255 more per part at quantity 100 on the check date.

PIN ASSIGNMENTS FOR THIS REVISION ONLY
D0 PB3     D1 PB0     D2 PA5     D3 PA3     D4 PA1
USB bypass gate PB12; battery bypass gate PA2 (both active low).
VBUS detector PA6 / ADC6; divider 100k + 100k, nominal VBUS / 2.
Divider draws 25 uA from 5 V USB; source impedance is 50k ohms.
At 4.5 V VBUS, including 1% resistor tolerance and 2 uA input leakage,
the minimum sense voltage is 2.1275 V, above the 1.8 V input-high
requirement at 3.3 V VDD (CH32X035 datasheet v2.3, table 3-13).
Keep sense-pin internal pulls disabled. Verify input leakage, threshold
margin and ADC settling / disconnect timing in the power-control bench test.
Each enabled MOSFET gate pull-up draws 3 uA at 3 V VSYS.
The larger gate resistors slow passive turn-off during GPIO high impedance;
reset and hot-unplug behavior remain part of required bench validation.
D1 LED PB11; D2 LED PA4. Touch PA0 / ADC0 (TKey). Native USB uses the original dedicated USB pins.
Use the schematic's physical pin numbers as the electrical authority.

FIRMWARE / BENCH VALIDATION STILL REQUIRED
This is not an autonomous ideal-diode controller. Firmware must leave the
inactive channel off, use break-before-make, and turn the USB channel off
before a falling USB supply can discharge VSYS through the LDO. A stalled
MCU or delayed interrupt can defeat this protection. Existing released
FireFLY firmware does not implement this prototype's power control and
uses different external pin aliases; it must not be used unchanged.

The body-diode startup drop can put the MCU below its USB operating voltage.
Factory ROM USB bootloader recovery therefore remains unverified, even if
application firmware later enables the bypass. Verify power-up, reset,
watchdog, USB hot-unplug, USB suspend, battery-only and dual-supply operation
with an oscilloscope before release. USB supply selection alone does not
verify USB suspend current compliance.

CR2032 is an input, with no charger or undervoltage cutoff. The LEDs are not
rated for the full CR2032 discharge range. USB tongue shortening, retention,
contact finish and mechanical fit still require physical validation.

DESIGN FILES
Open FireFLY-power-gpio.kicad_pro in KiCad.
Build scripts recreate placement/schematic, not a validated routed release:
  scripts/build_power_gpio_schematic.py
  scripts/build_power_gpio.py (KiCad Python; resets moved routing)
  scripts/check_power_gpio_grid.py (KiCad Python)
  scripts/check_power_gpio_spacing.py (KiCad Python)
  scripts/check_power_gpio_pad_spacing.py (KiCad Python)
  scripts/export_power_gpio.py (fabrication export; requires passing checks)
The native saved PCB is the authority for the current routing state.

PG.4 single-board fabrication files: manufacturing/jlcpcb/power-gpio-prototype/
Use this revision's matched placement data for any future assembly order;
the ordered revision's BOM/CPL and panels are not compatible with PG.4.

PG.4 PANELS (2026-10-19)
2x2: manufacturing/jlcpcb/power-gpio-panel-2x2 (41 x 36 mm; 60 placements).
3x3: manufacturing/jlcpcb/power-gpio-panel-3x3 (58 x 48 mm; 135 placements).
Both include exact copies of this board, new matched BOM/CPL and Gerbers.
Five-hole USB-tip tabs are inset 0.04 mm to clear the shortened contacts;
castellated edges remain free. Panel DRC and replication checks pass.
These new panel BOM/CPL files match PG.4; the older ordered files do not.
See each panel README for native-angle placement review and tip finishing.
