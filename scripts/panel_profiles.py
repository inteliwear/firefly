"""Source selection and assembly metadata for the two FireFLY panel revisions."""
from pathlib import Path
import csv
from kicad_sexp import parse, all as items, uq

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ('ordered', 'power-gpio')

def profile(variant, size):
    pg = variant == 'power-gpio'
    family = 'power-gpio' if pg else 'castellated'
    folder = f'{family}-panel-{size}x{size}'
    return dict(
        variant=variant,
        source=ROOT/('hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb' if pg else 'hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb'),
        name=f'FireFLY-{family}-panel-{size}x{size}',
        out=ROOT/'manufacturing/jlcpcb'/folder,
        report=ROOT/'reports'/folder,
        placements_per_unit=15 if pg else 12,
        tip_row_offset_mm=.36 if pg else .25,
        mouse_bite_pitch_mm=1.25 if pg else 1.05,
        mouse_bite_first_y_mm=2.5 if pg else 2.9,
    )

def placement_rotation(variant, footprint, lcsc=None):
    """JLC/EasyEDA C845587 pin 1 is bottom-left at zero; KiCad is top-left.

    A -90 degree correction puts pin 1 bottom-right on the current Q1.
    Verified against all six numbered pads, not just the package outline.
    """
    angle = footprint.GetOrientationDegrees()
    if variant == 'power-gpio' and lcsc == 'C845587':
        angle -= 90
    return angle % 360


def assembly_source(variant, board):
    """Return BOM and CPL templates with part-specific JLC rotation corrections."""
    if variant == 'ordered':
        base=ROOT/'manufacturing/jlcpcb/castellated-10x10'
        return (list(csv.DictReader((base/'FireFLY-castellated-BOM.csv').open())),
                list(csv.DictReader((base/'FireFLY-castellated-CPL.csv').open())))
    source=profile(variant,2)['source'].with_suffix('.kicad_sch')
    properties={}
    for symbol in items(parse(source.read_text()),'symbol'):
        p={uq(x[1]):uq(x[2]) for x in items(symbol,'property')}
        if p.get('LCSC'):
            ref=p['Reference']
            if ref in properties:
                assert (properties[ref]['MPN'],properties[ref]['LCSC'])==(p['MPN'],p['LCSC'])
            properties[ref]=p
    assert len(properties)==15
    footprints={f.GetReference():f for f in board.GetFootprints()}
    groups={};cpl=[]
    for ref,p in sorted(properties.items()):
        f=footprints[ref]
        package=('0402' if ref.startswith(('C','R')) else {
            'D1':'SMD1313-4P','D2':'SMD1313-4P','U1':'QFN-20-EP(3x3)',
            'U2':'X2SON-4(1x1)','Q1':'SOT-363','SW1':'SMD,2.5x1.6mm'}[ref])
        key=(p['MPN'],package,p['LCSC'])
        groups.setdefault(key,[]).append(ref)
        cpl.append({'Designator':ref,'Mid X':'','Mid Y':'','Layer':'Top',
                    'Rotation':f'{placement_rotation(variant, f, p["LCSC"]):g}'})
    bom=[{'Comment':mpn,'Designator':','.join(refs),'Footprint':package,'LCSC Part #':lcsc}
         for (mpn,package,lcsc),refs in groups.items()]
    return bom,cpl
