FireFLY prototype manufacturing files
FireFLY-9p5-2layer-prototype.zip: actual 9.5 x 9.5 mm board, updated wordmark.
FireFLY-10x10-QUOTE-ONLY.zip: enlarged outline for quoting; not for manufacture.
FireFLY-BOM.csv: 9 part types / 12 fitted components.
FireFLY-CPL.csv: 12 top-side placements. KiCad absolute coordinates in mm, X right/Y up. Part-specific rotations must be checked in the assembly viewer.
Both variants are single boards, not assembly panels. The same BOM/CPL applies to both because component positions are unchanged.
Existing LED land-pattern and USB connector review holds remain unresolved.

2026-10-16 diode update: D3 = B5819WT / C7502714 (SOD-523).
Existing footprint retained: 0.6 x 0.7 mm pads, 1.4 mm center spacing.
Cathode is pad 1 / VSYS (board VCC); anode is pad 2 / VBUS.
Q1 JLC CPL rotation is 0 degrees; verify orientation in JLC assembly preview.
