"""Audit copper lands and exposed solder areas separately (KiCad Python)."""
import json, os
from pathlib import Path
import pcbnew as k, wx
from shapely.geometry import Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
app = wx.AppConsole()
b = k.LoadBoard(str(ROOT / 'hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb'))

def shape(poly):
    return unary_union([
        Polygon([(k.ToMM(poly.COutline(i).CPoint(j).x),
                  k.ToMM(poly.COutline(i).CPoint(j).y))
                 for j in range(poly.COutline(i).PointCount())])
        for i in range(poly.OutlineCount())
    ])

pads, masks = [], []
for f in b.GetFootprints():
    # External contact geometry is checked by native copper/edge DRC.
    if f.GetReference() in ['E1', 'J1'] or f.GetReference().startswith('TP'):
        continue
    for p in f.Pads():
        if p.IsOnLayer(k.F_Mask):
            poly = k.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(poly, k.F_Mask,
                                      p.GetSolderMaskExpansion(k.F_Mask), k.FromMM(.0005))
            masks.append(shape(poly))
        if p.IsOnLayer(k.F_Cu):
            pads.append((f.GetReference(), p.GetNumber(), p.GetNetname(),
                         shape(p.GetEffectivePolygon(k.F_Cu))))
mask = unary_union(masks)
pairs = []
for i, (ref, num, net, copper) in enumerate(pads):
    exposed = copper.intersection(mask)
    for ref2, num2, net2, copper2 in pads[:i]:
        gap = copper.distance(copper2)
        if gap >= .25:
            continue
        exposed2 = copper2.intersection(mask)
        solder_gap = exposed.distance(exposed2) if not exposed.is_empty and not exposed2.is_empty else None
        pairs.append(dict(pads=[ref+'.'+num, ref2+'.'+num2], nets=[net, net2],
                          same_net=net == net2, same_component=ref == ref2,
                          copper_gap_mm=round(gap, 6),
                          exposed_solder_gap_mm=round(solder_gap, 6) if solder_gap is not None else None))
pairs.sort(key=lambda p: p['copper_gap_mm'])
violations = [p for p in pairs if not p['same_net'] and
              p['exposed_solder_gap_mm'] is not None and p['exposed_solder_gap_mm'] < .14999]
cross = [p for p in pairs if not p['same_component']]
r = {
    'method': 'Top copper polygons and their intersection with actual solder-mask openings, including mask expansion. Excludes external contacts and touch electrode. Conservative package/lead gaps are audited separately. Polygon approximation may differ slightly from native DRC.',
    'minimum_exposed_solder_gap_mm': .15,
    'minimum_between_component_copper_gap_mm': min(p['copper_gap_mm'] for p in cross),
    'pairs_below_0_25_mm': pairs,
    'exposed_solder_violations': violations,
    'between_component_copper_violations': [p for p in cross if p['copper_gap_mm'] < .14999],
    'mask_defined_ldo_note': 'U2 uses the unmodified KiCad DQN0004A land pattern. Its ~0.120 mm copper gap is partially under solder mask; exposed solder spacing is ~0.220 mm, matching the TI layout drawing. This is not a DRC waiver.',
    'ldo_layout_source': 'https://www.ti.com/lit/ds/symlink/tlv713p.pdf#page=37',
}
(ROOT / 'reports/castellated-power-gpio/pad-spacing.json').write_text(json.dumps(r, indent=2))
print(json.dumps({key: r[key] for key in ['minimum_between_component_copper_gap_mm',
                                        'exposed_solder_violations', 'between_component_copper_violations']}), flush=True)
os._exit(1 if violations or r['between_component_copper_violations'] else 0)
