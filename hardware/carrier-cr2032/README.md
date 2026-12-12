# FireFLY coin-cell pendant carrier — prototype

Open `FireFLY-CR2032.kicad_pro` in KiCad 10. The ordered FireFLY module is unchanged; this is a separate carrier.

## Mechanical layout

- 20 mm diameter round main PCB, 1.6 mm thick, two copper layers.
- Two rounded battery-holder ears extend the PCB to 24 mm across that axis.
- Opposite USB: 5.4 mm outer-diameter pendant eye with a 2 mm hole and 4 mm neck. Minimum radial wall is 1.7 mm. Strength has not been load-tested.
- USB shell opening: 8.8 mm wide, beginning at x = 103.4 mm, 1.7 mm deeper than the first layout. The mouth flares to 12.4 mm. FireFLY tongue remains component-free.
- MYOUNG MY-2032-08-R replaceable CR2032 clip underneath. Manufacturer drawing specifies 21.75 mm land-center spacing, 1.75 × 5.6 mm lands, and approximately 22.8 mm overall clip width. PCB ears support both solder feet.
- The 6 mm negative cell contact is offset 2.5 mm from the cell center, remaining within its negative face. No paste is deposited on this contact. Use ENIG for the exposed cell contact; validate contact pressure on a prototype.
- Holder STEP is an explicitly simplified mechanical envelope, not a detailed stamping model. Physical cable insertion and cell retention remain prototype checks. Cable overmolds vary.

## Circuit and prototyping

FireFLY BAT and GND accept the cell. Its existing USB/battery selection supplies VCC. The 1 × 1 mm TPS7A0233PDQNR supplies only the accelerometer and I²C pull-ups. EN is tied to input, exposed pad to GND. It does not regulate the FireFLY MCU supply. Below dropout, the sensor rail follows the cell.

SC7A20HTR is a 2 × 2 mm accelerometer, I²C address `0x19`:

| Signal | FireFLY pad | MCU pin |
| --- | --- | --- |
| SDA | D0 | PB3 |
| SCL | D1 | PB0 |
| INT1 | D2 | PA6 |
| Free GPIO | D3 | PA3 |
| Free GPIO | D4 | PA2 |

Use software I²C with open-drain outputs and MCU internal pull-ups disabled. External 4.7 kΩ pull-ups connect to the sensor's 3V3 rail. Do not drive SDA/SCL push-pull to USB-powered VCC. Sensor pin 4 connects to GND; pin 11 and INT2 remain unconnected.

Top prototyping pads have 2 mm pitch. P1–P4 are isolated solder islands. Other pads expose VCC, BAT, GND, 3V3 and D0–D4. The covered underside touch electrode is not an accessible touch button on this carrier.

Use a primary CR2032, positive face toward the clip. There is no charger. Battery runtime and LED brightness limits need measurements on hardware; a coin cell is not a high-current supply.

## JLCPCB sourcing

Every new assembled component has a JLCPCB code in `parts.json`. `assembly/JLCPCB-BOM.csv` and `assembly/JLCPCB-CPL.csv` contain the nine carrier components. CPL origin is PCB coordinate (100, 100) mm; the holder has a 90° supplier-footprint rotation correction. Review the JLC placement preview before ordering. The holder and LDO are Extended parts; passives are Basic choices. JLC lists the SC7A20HTR as **Standard-only assembly with X-ray**, so this carrier is not an Economic PCBA quote. Fit the existing FireFLY module and cell after carrier assembly.

Sources:

- [MY-2032-08-R / C964832](https://jlcpcb.com/partdetail/MYOUNG-MY_2032_08R/C964832); manufacturer drawing saved in `references/MY-2032-08.pdf`.
- [TPS7A0233PDQNR / C2860046](https://jlcpcb.com/partdetail/TexasInstruments-TPS7A0233PDQNR/C2860046); [TI datasheet](https://www.ti.com/lit/ds/symlink/tps7a02.pdf).
- [SC7A20HTR / C19274408](https://jlcpcb.com/partdetail/20603496-SC7A20HTR/C19274408); manufacturer datasheet saved in `references/SC7A20H.pdf`.

## Rebuild

Run `scripts/build_carrier_models.py` with FreeCAD Python, `scripts/build_carrier_schematic.py` with Python, and `scripts/build_carrier.py` / `scripts/route_carrier.py` with KiCad Python. Export the schematic XML netlist, run KiCad DRC to `reports/carrier-cr2032/drc.json`, then run `scripts/finalize_carrier.py` with Python to remove unused vias and reconcile net names. Building placement resets tracks. Reports and review renders live in `reports/carrier-cr2032/`.

KiCad 10.0.4 validation: zero DRC violations, zero unconnected items, zero schematic-parity findings, and zero ERC errors or warnings. All remaining vias use 0.6 mm lands / 0.3 mm drills and are tented on both sides. Physical cable fit, cell retention and battery runtime remain prototype checks.
