FireFLY
=======
Tiny CH32X035 USB board. KiCad 10 project.

WEBSITE AND ARDUINO
website/dist/ contains the static website, interactive pinout and downloads.
arduino/ contains the FireFLY core, installer and examples; read arduino/README.txt.
USB support is compile-tested; physical board validation remains outstanding.

WHERE EVERYTHING LIVES
hardware/              Active board, schematic, project and local libraries.
hardware/models/       Component 3D models, referenced relative to the project.
hardware/exports/      Assembled STEP model.
hardware/data/         BOM source, geometry and stable schematic identifiers.
docs/pdf/              Circuit schematic and visual pinout / usage guide.
docs/renders/          Top and bottom board views.
docs/pinout/           Standalone pinout PNG and SVG.
docs/quotes/           Dated cost estimates and supplier part data.
docs/reviews/          USB connector review.
manufacturing/jlcpcb/  BOM, placement file, Gerbers and upload ZIPs.
scripts/               Schematic, guide, geometry and validation helpers.
reports/               DRC/ERC, netlist, audits and migration manifest.
references/            Datasheets and original PCB USB connector resources.
archive/               Earlier revisions, routing trials and downloaded tools.
                       Preserved locally; excluded from Git.

CURRENT CASTELLATED BOARD AND PANELS
Board: hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb
10 x 10 mm overall, including USB; two layers, 0.8 mm thick.
Single-board outputs: manufacturing/jlcpcb/castellated-10x10/
2 x 2 panel: manufacturing/jlcpcb/castellated-panel-2x2/ (41 x 36 mm)
3 x 3 panel: manufacturing/jlcpcb/castellated-panel-3x3/ (58 x 48 mm)
Each panel folder has its own matching Gerbers, BOM, CPL and assembly ZIP.
These prototype panels attach only at the USB tip. Read their README before
ordering: tip trimming is required and single-ended support needs JLC review.

ORIGINAL SOLDER-PAD FILES
Board: hardware/FireFLY.kicad_pcb
Schematic: hardware/FireFLY.kicad_sch
BOM: manufacturing/jlcpcb/FireFLY-BOM.csv
Placement: manufacturing/jlcpcb/FireFLY-CPL.csv
Prototype Gerbers: manufacturing/jlcpcb/FireFLY-9p5-2layer-prototype.zip
Quote package: manufacturing/jlcpcb/FireFLY-quote-package.zip

The actual board is 9.5 x 9.5 mm overall, two copper layers, 0.8 mm thick.
The separate 10 x 10 mm variant changes only the outline for pricing.
Files marked QUOTE-ONLY are not for manufacture: the USB outline is altered.

STATUS
Engineering prototype. Existing USB connector and LED land-pattern review
holds remain; see docs/design-notes.txt and docs/reviews/.
Relocation checks: zero PCB DRC violations / unconnected items; zero ERC
violations. These checks do not resolve the existing manufacturing holds.

DEVELOPMENT
scripts/validate_final.py and refresh_geometry.py use KiCad's Python with
pcbnew and wx. build_readable_schematic.py uses the KiCad symbol library at
its standard macOS path. build_visual_guide.py needs ReportLab and the macOS
supplemental fonts. Paths to project data are relative to the scripts.
See scripts/README.txt for check commands.

MIGRATION
Moved from Documents/playground/tiny-ch32x035 on 2026-10-16. Every original
regular file was verified by SHA-256 before adjusting project paths.
reports/migration-manifest.json records original and new locations and the
original hashes. Older archive scripts retain their historical paths.
The main Git repository keeps the hardware, Arduino support and website together.
No remote is configured for the main repository. The website also retains its
separate Sites deployment history; its source files are included in the main repo.
