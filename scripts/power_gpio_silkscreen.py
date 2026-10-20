"""Apply the reviewed PG.4 silkscreen layout with aligned, matching pin labels."""
import json
from pathlib import Path

def apply_board(board):
    import pcbnew as k
    root = Path(__file__).resolve().parents[1]
    layout = json.loads((root/'hardware/variants/castellated-power-gpio/silkscreen-layout.json').read_text())
    drawings = {g.m_Uuid.AsString(): g for g in board.GetDrawings()}
    removed=[]
    for uid in layout['remove']:
        g=drawings.pop(uid,None)
        if g is not None:
            removed.append(g)
            board.Remove(g)
    def point(values):
        return k.VECTOR2I(k.FromMM(values[0]), k.FromMM(values[1]))
    for row in layout['items']:
        g = drawings[row['uuid']]
        assert g.GetLayer() in (k.F_SilkS, k.B_SilkS)
        if row['type'] == 'gr_text':
            assert g.GetText() == row['text']
            g.SetPosition(point(row['at']))
            g.SetTextSize(point(row['size']))
            g.SetTextThickness(k.FromMM(row['width']))
        else:
            g.SetStart(point(row['start']))
            g.SetEnd(point(row['end']))
            g.SetWidth(k.FromMM(row['width']))
    return removed
