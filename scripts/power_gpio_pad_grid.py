"""PG.4 castellations: shared 2 mm grid, original top lands, smaller bottom lands.

Placement helper only; it does not repair routes after moving pads.
"""
from pathlib import Path
POSITIONS = {
    'TP6': (94.45, 97.0), 'TP2': (94.45, 99.0),
    'TP3': (94.45, 101.0), 'TP4': (94.45, 103.0),
    'TP5': (96.45, 95.0), 'TP1': (98.45, 95.0),
    'TP9': (96.45, 105.0), 'TP10': (98.45, 105.0),
}
LABELS = {'TP6':'D3','TP2':'D2','TP3':'D1','TP4':'D0','TP5':'D4','TP1':'VCC','TP9':'GND','TP10':'BAT'}
VALUES = {'TP6':'D3 / PA3','TP2':'D2 / PA5','TP3':'D1 / PB0','TP4':'D0 / PB3','TP5':'D4 / PA1','TP1':'VCC / VSYS','TP9':'GND','TP10':'BAT'}
FOOTPRINT = 'Castellated_D0.6_P1.2_P1.1'

def apply_board(board, library):
    import pcbnew as k
    fs = {f.GetReference(): f for f in board.GetFootprints()}
    # Translate the battery icon with the top/bottom pad pairs, once.
    pair_delta = k.FromMM(POSITIONS['TP9'][0])-fs['TP9'].GetPosition().x
    for g in board.GetDrawings():
        if g.GetLayer() == k.B_SilkS and g.GetClass() != 'PCB_TEXT':
            p = g.GetPosition()
            if 96.9 < k.ToMM(p.x) < 97.6 and 104.2 < k.ToMM(p.y) < 104.9:
                g.Move(k.VECTOR2I(pair_delta, 0))
    for ref, (x,y) in POSITIONS.items():
        f = fs[ref]
        new = k.VECTOR2I(k.FromMM(x),k.FromMM(y)); delta = new-f.GetPosition()
        f.SetPosition(new); f.SetValue(VALUES[ref]); f.SetFPIDAsString('FireFLY:'+FOOTPRINT)
        for p in f.Pads():
            p.SetSize(k.F_Cu,k.VECTOR2I(k.FromMM(1.1),k.FromMM(1.1)))
            p.SetSize(k.B_Cu,k.VECTOR2I(k.FromMM(1.2),k.FromMM(1.2)))
        for g in board.GetDrawings():
            if g.GetClass() == 'PCB_TEXT' and g.GetText() == LABELS[ref]:g.Move(delta)
    library = Path(library)
    source = (library/'Castellated_D0.6_P1.4_P1.1.kicad_mod').read_text()
    (library/(FOOTPRINT+'.kicad_mod')).write_text(source.replace('Castellated_D0.6_P1.4_P1.1',FOOTPRINT).replace('(size 1.4 1.4)','(size 1.2 1.2)'))

def apply_schematic(sheet):
    import json
    from kicad_sexp import all, uq
    for symbol in all(sheet,'symbol'):
        props = {uq(p[1]):p for p in all(symbol,'property')}
        ref = uq(props['Reference'][2])
        if ref in POSITIONS:
            props['Footprint'][2] = json.dumps('FireFLY:'+FOOTPRINT)
            props['Value'][2] = json.dumps(VALUES[ref])
