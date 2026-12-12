"""Drop vias used only as same-layer junctions, retaining their connections."""
from pathlib import Path
import re,json,math,uuid
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'hardware/carrier-cr2032';R=ROOT/'reports/carrier-cr2032'
f=P/'FireFLY-CR2032.kicad_pcb';s=f.read_text();drc=json.loads((R/'drc.json').read_text())
unused=[v['items'][0]['pos'] for v in drc['violations'] if v['type']=='via_dangling']
segments=re.findall(r'\n\t\(segment\n.*?\n\t\)',s,re.S)
vias=re.findall(r'\n\t\(via\n.*?\n\t\)',s,re.S)
for pos in unused:
 center=(pos['x'],pos['y']);found=[]
 for v in vias:
  p=tuple(map(float,re.search(r'\(at ([^ ]+) ([^)]+)\)',v).groups()))
  if math.dist(p,center)<.001:found.append(v)
 if not found:continue
 v=found[0];net=re.search(r'\(net "([^"]+)"\)',v).group(1)
 for t in segments:
  if f'(net "{net}")' not in t:continue
  for key in ['start','end']:
   m=re.search(r'\('+key+r' ([^ ]+) ([^)]+)\)',t);p=tuple(map(float,m.groups()))
   if .00001 < math.dist(p,center)<.375:
    layer=re.search(r'\(layer "([^"]+)"\)',t).group(1)
    extra=f'\n\t(segment\n\t\t(start {p[0]:.6f} {p[1]:.6f})\n\t\t(end {center[0]:.6f} {center[1]:.6f})\n\t\t(width 0.15)\n\t\t(layer "{layer}")\n\t\t(net "{net}")\n\t\t(uuid "{uuid.uuid4()}")\n\t)'
    s=s.rstrip();s=s[:-1]+extra+'\n)\n'
 s=s.replace(v,'');vias.remove(v)
# Via holes underneath the battery must be mask-covered on both sides.
for v in vias:
 if '(tenting' not in v:s=s.replace(v,v.replace('\n\t\t(drill','\n\t\t(tenting front back)\n\t\t(drill'))
f.write_text(s)
print('Removed',len(unused),'unused vias')
# Link the editable schematic to the PCB without changing any copper geometry.
mapping=json.loads((P/'schematic-map.json').read_text());s=f.read_text()
for block in re.findall(r'\n\t\(footprint .*?\n\t\)',s,re.S):
 m=re.search(r'\(property "Reference" "([^"]+)"',block)
 if not m or m.group(1) not in mapping['symbols']:continue
 path=f'\n\t\t(path "/{mapping["sheet"]}/{mapping["symbols"][m.group(1)]}")'
 new=re.sub(r'\n\t\t\(path "[^"]*"\)','',block)
 new=new[:-3]+path+'\n\t)';s=s.replace(block,new)
f.write_text(s)
# Drop short open branches iteratively, checking that no net becomes disconnected.
import subprocess
cli='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
for attempt in range(20):
 subprocess.run([cli,'pcb','drc','--format','json','-o',str(R/'drc.json'),str(f)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 d=json.loads((R/'drc.json').read_text());dangling=[v['items'][0]['uuid'] for v in d['violations'] if v['type']=='track_dangling']
 if not dangling:break
 original=f.read_text();s=original
 for block in re.findall(r'\n\t\(segment\n.*?\n\t\)',s,re.S):
  if any(u in block for u in dangling):s=s.replace(block,'')
 f.write_text(s)
 subprocess.run([cli,'pcb','drc','--format','json','-o',str(R/'drc.json'),str(f)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 after=json.loads((R/'drc.json').read_text())
 if len(after['unconnected_items'])>len(d['unconnected_items']):
  f.write_text(original);raise RuntimeError('Branch cleanup would disconnect a net; restored board')
print('Final DRC',len(d['violations']),'violations;',len(d['unconnected_items']),'unconnected')
# Match KiCad's hierarchical net names, including intentional no-connect pads.
import xml.etree.ElementTree as ET
expected={}
for net in ET.parse(R/'netlist.xml').getroot().find('nets'):
 for node in net.findall('node'):expected[(node.get('ref'),node.get('pin'))]=net.get('name')
s=f.read_text();renames={}
for block in re.findall(r'\n\t\(footprint .*?\n\t\)',s,re.S):
 ref=re.search(r'\(property "Reference" "([^"]+)"',block).group(1)
 if ref=='H1' and 'board_only' not in block:
  new=block.replace('(attr ','(attr board_only ',1) if '(attr ' in block else block[:-3]+'\n\t\t(attr board_only)\n\t)'
  s=s.replace(block,new)
 for pad in re.findall(r'\n\t\t\(pad .*?\n\t\t\)',block,re.S):
  pin=re.search(r'\(pad "([^"]*)"',pad).group(1);old=re.search(r'\(net "([^"]+)"\)',pad)
  if old and (ref,pin) in expected:
   name=old.group(1);new=expected[(ref,pin)]
   assert name not in renames or renames[name]==new,(ref,pin,name,new)
   renames[name]=new
s=re.sub(r'\(net "([^"]+)"\)',lambda m:'(net "'+renames.get(m.group(1),m.group(1))+'")',s);f.write_text(s)
subprocess.run([cli,'pcb','drc','--schematic-parity','--format','json','-o',str(R/'drc.json'),str(f)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
d=json.loads((R/'drc.json').read_text())
print('DRC / connectivity / schematic parity:',len(d['violations']),len(d['unconnected_items']),len(d['schematic_parity']))
