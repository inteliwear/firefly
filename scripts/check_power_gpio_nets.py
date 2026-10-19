"""Compare this PCB against a KiCad XML netlist exported from its schematic.
Run from the repository root with KiCad Python after exporting to
.build/power-gpio/net.xml.
"""
import pcbnew as k,wx,os,json,xml.etree.ElementTree as ET
from pathlib import Path
app=wx.AppConsole();b=k.LoadBoard('hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb');xml=ET.parse('.build/power-gpio/net.xml');s={}
for net in xml.findall('./nets/net'):
 for node in net.findall('node'):s[(node.get('ref'),node.get('pin'))]=net.get('name')
errs=[];count=0
for f in b.GetFootprints():
 for p in f.Pads():
  if not p.GetNumber():continue
  key=(f.GetReference(),p.GetNumber());a=s.get(key);a=a.lstrip('/') if a else a;c=p.GetNetname();count+=1
  # KiCad names explicit NC pads as unconnected-(...). Board retains NC_* aliases.
  if a!=c and not (a and a.startswith('unconnected-') and c.startswith('NC_')):errs.append([*key,a,c])
Path('reports/castellated-power-gpio/netlist-match.json').write_text(json.dumps({'pads_checked':count,'mismatches':errs},indent=2));print(count,errs,flush=True);os._exit(0)
