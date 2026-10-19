"""Side-by-side review of the saved pre-cleanup and current layer previews."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/'reports/castellated-power-gpio'
OUT = REPORT/'cleanup'
NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)
for side in ['top','bottom']:
    root = ET.Element('{'+NS+'}svg', {'width':'2440','height':'1430','viewBox':'0 0 2440 1430'})
    ET.SubElement(root,'{'+NS+'}rect',{'width':'2440','height':'1430','fill':'#fafbf9'})
    for x,folder,label in [(0,OUT/'before','BEFORE · 85e30c9'),(1240,REPORT/'layers','AFTER · ROUTING CLEANUP')]:
        text = ET.SubElement(root,'{'+NS+'}text',{'x':str(x+60),'y':'55','font-family':'Helvetica,Arial,sans-serif','font-size':'30','font-weight':'700','fill':'#172e3c'})
        text.text = label
        panel = ET.parse(folder/(side+'-layers.svg')).getroot()
        panel.set('x',str(x));panel.set('y','90')
        root.append(panel)
    svg = OUT/(side+'-before-after.svg')
    ET.ElementTree(root).write(svg,encoding='utf-8',xml_declaration=True)
    svg.write_text('\n'.join(s.rstrip() for s in svg.read_text().splitlines())+'\n')
    subprocess.run(['rsvg-convert',str(svg),'-o',str(OUT/(side+'-before-after.png'))],check=True)
    print(svg.relative_to(ROOT))
