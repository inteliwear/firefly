"""Place the two finished panels side by side for review, not fabrication."""
from pathlib import Path
import pcbnew as k,wx
from kikit.panelize import Panel,Origin
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/cad'
OUT.mkdir(exist_ok=True)
p=OUT/'FireFLY-panel-comparison.kicad_pcb'
app=wx.App(False)
source=k.LoadBoard(str(ROOT/'manufacturing/jlcpcb/panel-3x3/FireFLY-panel-3x3.kicad_pcb'))
panel=Panel(str(p))
panel.inheritDesignSettings(source)
panel.inheritCopperLayers(source)
panel.inheritEnabledLayers(source)
panel.inheritLayerNames(source)
for size,x in [(3,50),(2,106.5)]:
 panel.appendBoard(ROOT/f'manufacturing/jlcpcb/panel-{size}x{size}/FireFLY-panel-{size}x{size}.kicad_pcb',k.VECTOR2I(k.FromMM(x),k.FromMM(50)),origin=Origin.TopLeft,refRenamer=lambda n,r:f'P{n}_{r}',inheritDrc=False,interpretAnnotations=False)
title=k.TITLE_BLOCK();title.SetTitle('FireFLY panel size comparison — REVIEW ONLY')
panel.setTitleBlock(title)
panel.save(reconstructArcs=True,refillAllZones=True)
p.write_text(p.read_text().replace('${KIPRJMOD}/../../../hardware/models/','${KIPRJMOD}/../../hardware/models/'))
(OUT/'README.txt').write_text('Side-by-side panel comparison for review only.\nUse the individual manufacturing/jlcpcb/panel-3x3 and panel-2x2 files to order.\n')
print(p)
