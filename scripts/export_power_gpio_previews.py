"""Export readable copper/silkscreen previews from the current PG.4 board."""
from pathlib import Path
import hashlib
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / 'hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb'
OUT = ROOT / 'reports/castellated-power-gpio/layers'
CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)
OUT.mkdir(parents=True, exist_ok=True)
sha = hashlib.sha256(BOARD.read_bytes()).hexdigest()

def element(parent, tag, text=None, **attrs):
    node = ET.SubElement(parent, '{'+NS+'}'+tag, {k.replace('_','-'):str(v) for k,v in attrs.items()})
    node.text = text
    return node

with tempfile.TemporaryDirectory() as temp:
    for side, prefix, color in [('top','F','#c34f43'), ('bottom','B','#387da3')]:
        raw = Path(temp) / (side+'.svg')
        command = [CLI,'pcb','export','svg','--layers',f'{prefix}.Cu,{prefix}.Silkscreen,Edge.Cuts',
                   '--mode-single','--page-size-mode','2','--exclude-drawing-sheet',
                   '--subtract-soldermask','-o',str(raw),str(BOARD)]
        if side == 'bottom':
            command.insert(4, '--mirror')
        subprocess.run(command, check=True)
        board = ET.fromstring(raw.read_text())
        x,y,w,h = map(float,board.attrib['viewBox'].split())
        board.attrib.update(x='50',y='170',width='1100',height='1100',
                            viewBox=f'{x-.7} {y-.7} {w+1.4} {h+1.4}')
        # Keep every plotted shape; change only presentation colors.
        for node in board.iter():
            for key,value in list(node.attrib.items()):
                for old,new in [('#C83434',color),('#4D7FC4',color),
                                ('#F2EDA1','#172e3c'),('#E8B2A7','#172e3c'),
                                ('#D0D2CD','#4d5963')]:
                    value = value.replace(old,new)
                node.set(key,value)
        root = ET.Element('{'+NS+'}svg', {'width':'1200','height':'1340','viewBox':'0 0 1200 1340'})
        element(root,'title',f'FireFLY PG.4 — {side} copper and silkscreen')
        element(root,'desc',f'Source SHA-256: {sha}. Bottom is a mirrored, direct underside view. Enlarged preview, not print scale.')
        element(root,'rect',x=0,y=0,width=1200,height=1340,fill='#fafbf9')
        element(root,'text',f'FireFLY / {side.upper()}',x=60,y=72,font_family='Helvetica,Arial,sans-serif',font_size=38,font_weight=700,fill='#172e3c')
        view = 'Direct top view' if side=='top' else 'Direct underside view · mirrored'
        element(root,'text',f'PG.4  ·  {view}  ·  10 × 10 mm overall',x=60,y=111,font_family='Helvetica,Arial,sans-serif',font_size=22,fill='#556774')
        root.append(board)
        for xpos, label, ink in [(60,'Copper',color),(300,'Silkscreen','#172e3c'),(580,'Board outline','#4d5963')]:
            element(root,'rect',x=xpos,y=1294,width=18,height=18,rx=3,fill=ink)
            element(root,'text',label,x=xpos+30,y=1310,font_family='Helvetica,Arial,sans-serif',font_size=21,fill='#172e3c')
        svg = OUT / (side+'-layers.svg')
        ET.ElementTree(root).write(svg,encoding='utf-8',xml_declaration=True)
        svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
        subprocess.run(['rsvg-convert',str(svg),'-o',str(OUT/(side+'-layers.png'))],check=True)
        print(svg.relative_to(ROOT))
