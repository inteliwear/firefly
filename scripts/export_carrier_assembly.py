"""JLCPCB carrier BOM/CPL. FireFLY module and coin cell are fitted afterwards."""
from pathlib import Path
import json,csv,re
root=Path(__file__).resolve().parents[1];p=root/'hardware/carrier-cr2032';out=p/'assembly';out.mkdir(exist_ok=True)
parts=json.loads((p/'parts.json').read_text())['assembly_parts'];board=(p/'FireFLY-CR2032.kicad_pcb').read_text();positions={}
for f in re.findall(r'\n\t\(footprint .*?\n\t\)',board,re.S):
 ref=re.search(r'\(property "Reference" "([^"]+)"',f).group(1);at=re.search(r'\n\t\t\(at ([^)]+)\)',f).group(1).split();positions[ref]=[float(n) for n in at]
with (out/'JLCPCB-BOM.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
 for row in parts:
  ref=row['references'][0];footprint={'BT1':'MY-2032-08-R','U1':'LGA-12 2x2mm','U2':'X2SON-4 1x1mm'}.get(ref,'0402')
  w.writerow([row.get('part',row.get('value')),','.join(row['references']),footprint,row['lcsc']])
with (out/'JLCPCB-CPL.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
 for row in parts:
  for ref in row['references']:
   xyz=positions[ref];angle=xyz[2] if len(xyz)>2 else 0
   # Supplier clip zero has horizontal feet; our footprint has vertical feet.
   if ref=='BT1':angle=90
   w.writerow([ref,f'{xyz[0]-100:.4f}mm',f'{100-xyz[1]:.4f}mm',row['side'].capitalize(),f'{angle:g}'])
print('Exported 9 populated carrier components; origin 100,100 mm')
