"""Apply PG.3's internal pin allocation without changing external D0-D4 aliases."""
import json
from kicad_sexp import all, get, uq
q = json.dumps

def update_mcu_aliases(libs):
    for symbol in all(libs, 'symbol'):
        if uq(symbol[1]) != 'FireFLY:CH32X035_PG' and uq(symbol[1]) != 'CH32X035_PG':
            continue
        for unit in all(symbol, 'symbol'):
            for pin in all(unit, 'pin'):
                num = uq(get(pin, 'number')[1])
                if num in ('2', '11', '14'):
                    get(pin, 'name')[1] = q({'2': 'PA0 / TOUCH', '11': 'PB1', '14': 'PB12 / GATE_USB'}[num])

def apply_pg3_pinmap(sheet):
    if any(uq(n[1]) == 'TOUCH_PA0' for n in all(sheet, 'label')):
        return
    for label in all(sheet, 'label'):
        at = get(label, 'at')
        x, y = float(at[1]), float(at[2])
        if uq(label[1]) == 'GATE_USB' and abs(x-168.91) < .001 and abs(y-85.09) < .001:
            label[1] = q('TOUCH_PA0')
        elif uq(label[1]) == 'TOUCH_PB1':
            if abs(x-240.03) < .001 and abs(y-120.65) < .001:
                label[1] = q('GATE_USB')
                at[1:3] = ['168.91', '110.49']
            else:
                label[1] = q('TOUCH_PA0')
    for wire in all(sheet, 'wire'):
        pts = all(get(wire, 'pts'), 'xy')
        coords = {(round(float(p[1]), 2), round(float(p[2]), 2)) for p in pts}
        if coords == {(234.95, 120.65), (240.03, 120.65)}:
            pts[0][1:] = ['168.91', '110.49']
            pts[1][1:] = ['179.07', '110.49']
    for nc in all(sheet, 'no_connect'):
        at = get(nc, 'at')
        if abs(float(at[1])-179.07) < .001 and abs(float(at[2])-110.49) < .001:
            at[1:3] = ['234.95', '120.65']
    update_mcu_aliases(get(sheet, 'lib_symbols'))
