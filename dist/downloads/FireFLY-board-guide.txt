FireFLY — 10 mm castellated prototype
====================================
Eight plated half-holes on the three free edges; the USB tongue is unchanged.
Overall board envelope including tongue: 10.0 x 10.0 mm. Two copper layers,
0.8 mm board thickness. This is the active hardware design; the earlier solder-pad PCB is retired.

Contact construction: 0.6 mm plated drill. Top copper diameter is 1.1 mm
(0.25 mm ring); bottom copper diameter is 1.4 mm (0.40 mm ring). Drill centers lie on the routed board outline. Copper and mask
openings are on both faces; no paste on the castellations. Side pairs have
2.0 mm pitch and now align across the board, centered on the component body.
The four contacts opposite USB have 2.333333 mm pitch.

Placement revision: C1 moves 0.10 mm inward; D3 moves 0.08 mm inward
and 0.04 mm along its edge. Q1 and the adjacent resistors move 0.045 mm
inward, limited by the switch courtyard. R3, R4 and C2 retain their positions
to preserve power/boot routing and standard vias. The LEDs retain their
symmetric placement. USB outline tessellation is cleaned within 0.003 mm;
the contact geometry and overall dimensions are unchanged.

Pinout, direct underside view with USB pointing upward:

    BAT                          VCC
    GND                          D4
          D0    D1    D2    D3

D0 = PB3; D1 = PB0; D2 = PA6; D3 = PA3; D4 = PA2.
A0 = D2 / PA6; A1 = D1 / PB0; A2 = TOUCH / PB1.
Numbering starts at the GND-side corner and runs toward D4.
Update the Arduino support when using this renumbered revision.
IMPORTANT: D4 is PA2 in this variant, not PC19 as on the original board.
LED_LEFT = PB11; LED_RIGHT = PA4; touch = PB1. USB and BOOT are unchanged.
VCC is the selected system rail (VSYS), not a regulated 3.3 V output.
BAT is battery positive, GND is battery negative. No charger or cell protection.

Arduino: select FireFLY, then Tools > PCB version >
“10 mm castellated (D4 = PA2)”. The USB Serial and 1200-baud reset support remain.
CLI FQBN: firefly:ch32:firefly:revision=castellated
Install/update the local support with arduino/install.py if this menu is absent.
The original solder-pad selection remains the default.

Manufacture as a prototype:
- Select Castellated Holes = Yes at JLCPCB. This is an extra-cost PCB option.
- Two layers, 0.8 mm, 1 oz, ENIG, top-side assembly only.
- Standard 0.45 / 0.25 mm vias; no via-in-pad or filled/capped vias required.
- Minimum routed track/space: 0.10 / 0.10 mm.
- D3 is B5819WT / C7502714. Its new CPL rotation is 0 degrees.
- Q1 is SI2101A-TP / C6488156. JLC CPL rotation stays 0 degrees.
- BOM has 9 part types / 12 fitted components. Passives retain the selected
  basic-part codes. Confirm stock and assembly orientation during ordering.
- Current panels are manufacturing/jlcpcb/castellated-panel-2x2/ and
  manufacturing/jlcpcb/castellated-panel-3x3/. Each has matched BOM/CPL files.
  Both use connector-tip tabs, with mouse bites inset by 0.15 mm.
  Earlier solder-pad panels have been removed from the working tree.

Validation:
KiCad 10 DRC: 0 violations, 0 unconnected items. No DRC exclusions.
KiCad ERC: 0 violations. Schematic-to-PCB pin/net comparison passes.
USB contact positions, sizes, layers and nets match the saved baseline.
Geometry checks cover stack-up, castellations and no via drills in solder paste.
Arduino PadBlink compiled for this variant: 15,892 bytes flash / 3,036 bytes RAM.

Existing review holds are carried forward: physical USB connector fit and
contact compliance, and the WS2816A land pattern, still need validation.
DRC/ERC and compilation do not prove physical USB operation or assembly yield.

References used for the contact geometry:
https://jlcpcb.com/help/article/what-is-castellated-holes
https://jlcpcb.com/capabilities/pcb-capabilities/

Native source: hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb
Review images, schematic SVG, DRC/ERC and netlist: reports/castellated-10x10/
Manufacturing outputs: manufacturing/jlcpcb/castellated-10x10/
