FireFLY PG — GPIO-assisted power prototype
2026-10-19

STATUS: Routed engineering prototype, not a fabrication release.
Validation: 0 ERC violations; 87 pad/net matches; 0 unrouted connections;
0 copper clearance, short, hole or board-edge violations.
Five standard courtyard overlaps remain: D2/C1, R2/U1, R2/R1, R3/R4,
and U2/SW1. They have not been hidden or excluded. The independent maximum
package/lead envelope audit reports >=0.20 mm component separation.
Manufacturer DFM acceptance and runtime power/USB tests remain outstanding.
The ordered castellated revision is preserved at Git tag
castellated-pre-cleanup-2026-10-16. No ordered manufacturing files have
been replaced or uploaded by this revision.

POWER CIRCUIT
USB VBUS -> TLV71333PDQNR -> USB_3V3 -> HSSK8811 channel 1 -> VSYS
BAT input                          -> HSSK8811 channel 2 -> VSYS
MOSFET drains face the inputs; sources connect to VSYS. The body diodes
provide passive startup. Each gate has a 100k pull-up to VSYS. Driving a
gate LOW bypasses its diode. Reset/high impedance leaves both channels off.
The LDO is output-capacitor-free stable; input and MCU bypass capacitors
remain. Its active output discharge is isolated only while the USB MOSFET
is off. Its output is not inherently reverse-current protected.

PARTS
Q1 HSSK8811 / JLC C845587 / SOT-363 / Extended / Economic assembly
U2 TLV71333PDQNR / JLC C2867340 / X2SON-4, 1 x 1 mm / Extended / Economic
R4-R7 100k 0402 / intended Basic C25741
C1,C3 1uF 25V 0402 / C52923
JLC price and stock observations are in reports/castellated-power-gpio/
parts-check.json. Prices exclude feeder/setup, placement, loss and shipping.
HSSK8811's maximum body/lead envelope occupies approximately 40% less area
than KY6801, at about $0.0255 more per part at quantity 100 on the check date.

PIN ASSIGNMENTS FOR THIS REVISION ONLY
D0 PB3     D1 PB0     D2 PA5     D3 PA3     D4 PA1
USB bypass gate PA0; battery bypass gate PA2 (both active low).
VBUS detector PA6 / ADC6; divider 100k + 100k, nominal VBUS / 2.
D1 LED PB11; D2 LED PA4. Touch PB1. Native USB uses the original dedicated USB pins.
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
  scripts/check_power_gpio_spacing.py (KiCad Python)
The native saved PCB is the authority for the current routing state.
