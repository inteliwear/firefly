"""Render maximum package/lead outlines and the closest gaps (KiCad Python)."""
from pathlib import Path
import json,html,os
import pcbnew as k,wx
from shapely.geometry import Polygon
from shapely.ops import nearest_points,unary_union
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/castellated-power-gpio'
app=wx.AppConsole();b=k.LoadBoard(str(ROOT/'hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb'))
env=json.loads((OUT/'assembly-envelopes.json').read_text());report=json.loads((OUT/'assembly-spacing.json').read_text())
parts={r:unary_union([Polygon(p) for p in ps]) for r,ps in env.items()}
poly=k.SHAPE_POLY_SET();b.GetBoardPolygonOutlines(poly,False)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="1150" viewBox="0 0 15 11.5">','<rect width="15" height="11.5" fill="#f6f5ef"/>']
def tx(x,y,s,size=.16,color='#173c36'):
 svg.append(f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" fill="{color}">{html.escape(s)}</text>')
def xy(x,y):return x-94.0,y-94.25
def polygon(coords,fill,stroke,width=.012):
 pts=' '.join(f'{x-94.0},{y-94.25}' for x,y in coords)
 svg.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
for i in range(poly.OutlineCount()):
 c=poly.COutline(i);polygon([(k.ToMM(c.CPoint(j).x),k.ToMM(c.CPoint(j).y)) for j in range(c.PointCount())],'#e2e9df','#173c36',.025)
for r,ps in env.items():
 for p in ps:polygon(p,'#b4cbc1','#436d61')
 pt=parts[r].representative_point();x,y=xy(pt.x,pt.y);tx(x-.12,y+.04,r,.17)
# Highlight the closest physical gaps, independent of copper design rules.
closest=[p for p in report['pairs'] if p['gap_mm']<=.300001]
for i,p in enumerate(closest,1):
 a,c=nearest_points(*[parts[r] for r in p['parts']]);x1,y1=xy(a.x,a.y);x2,y2=xy(c.x,c.y)
 svg.append(f'<path d="M{x1},{y1} L{x2},{y2}" fill="none" stroke="#cf5e18" stroke-width=".025"/>')
 tx((x1+x2)/2+.025,(y1+y2)/2-.025,str(i),.13,'#a8400b')
 tx(10.8,1.8+i*.32,f'{i}. '+ ' / '.join(p['parts'])+f'  {p["gap_mm"]:.3f} mm',.16)
tx(.45,.35,'FireFLY — assembly spacing',.25)
tx(10.8,1.15,f'Minimum: {report["pairs"][0]["gap_mm"]:.3f} mm',.22)
tx(10.8,1.55,'Package and lead gaps',.18)
for i,s in enumerate(['Maximum package/lead envelopes.','Placement tolerance not included.','Copper pads use separate DRC rules.']):tx(.45,11.0+i*.16,s,.12)
svg.append('</svg>');(OUT/'spacing.svg').write_text('\n'.join(svg)+'\n');print('Saved spacing.svg',flush=True);os._exit(0)
