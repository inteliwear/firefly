FireFLY
=======
10 x 10 mm CH32X035 board, including the USB tongue. Two layers, 0.8 mm,
top-side components and eight castellated contacts. This is the active design.

OPEN IN KICAD 10
hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pro
The PCB and schematic are beside it. Shared footprints and 3D component
models live in hardware/Tiny.pretty/ and hardware/models/.

ORDERED VERSION — 16 OCTOBER 2026
The user reported ordering the castellated version. The precise submitted
panel size was not recorded, so all three current fabrication sets are kept:
  manufacturing/jlcpcb/castellated-10x10/         single board
  manufacturing/jlcpcb/castellated-panel-2x2/     4 boards, 41 x 36 mm
  manufacturing/jlcpcb/castellated-panel-3x3/     9 boards, 58 x 48 mm
Each folder has its own matching Gerbers, BOM, CPL and assembly ZIP.
The panel mouse bites enter the connector tip by 0.15 mm. Read the panel
README for depaneling/finishing instructions.

The ordered-version files were preserved byte-for-byte during cleanup.
manufacturing/ordered-castellated-2026-10-16.json records their hashes.
Git tag castellated-pre-cleanup-2026-10-16 preserves the full pre-cleanup state.
Reports are in reports/castellated-10x10/ and reports/castellated-panel-*/.
Physical USB fit, LED operation and assembly yield await hardware validation.

FIRMWARE AND WEBSITE
PG.4 with the FIREFLY drive uses FireFLY UF2. See arduino/UF2-README.txt
for Arduino setup and firmware/README.txt for the resident USB runtime.
For the October 16 board, see arduino/README.txt and select Tools > PCB
version > 10 mm castellated (D4 = PA2). This target replaces the UF2 runtime.

Upload normally without pressing BOOT. On the USB Serial target, select
USB automatic and the FireFLY serial port. Arduino resets the board over USB.
If Arduino cannot reset it, unplug USB and disconnect any battery. Press
and hold BOOT before plugging USB back in. Keep holding it as you plug in,
then release it once connected. This starts the factory loader, which
exits again after about a minute if no flashing tool is already waiting
(see AGENTS.md for the order of steps). Use USB
recovery for the USB Serial target, then switch back to USB automatic.
For a missing UF2 runtime, follow the resident recovery steps in
arduino/UF2-README.txt instead.

website/dist/ is the public site at https://firefly.inteliwear.xyz.
The hero, paired top/bottom renders, interactive model and pinout now show
the PG.4 GPIO-power prototype. Earlier cable/studio/walkthrough videos and
Arduino v0.1.0 are explicitly labeled as the October 16 ordered revision.

USEFUL FILES
hardware/variants/castellated-10x10/README.txt   current pinout and board notes
reports/castellated-10x10/top.png              current top view
reports/castellated-10x10/bottom.png           current underside view
reports/castellated-10x10/FireFLY-castellated.svg   circuit schematic
reports/castellated-10x10/FireFLY-castellated.step  assembled CAD model
references/                                  MCU, switch and USB sources
scripts/README.txt                           validation and export commands

CLEANUP
Obsolete solder-pad boards, quote-only variants, earlier panels, stale
PDFs/renders and obsolete generators have been removed. Recover them from
the pre-cleanup Git tag when needed. Untracked experimental work and nested
local histories were moved to ../.firefly-recovery-2026-10-16/.
The installed local Arduino toolchain cache is retained under .build/.

STUDIO FILM
renders/ contains the Blender scene, animated feature tour and hero stills.
See renders/README.txt for the reproducible rendering workflow.
