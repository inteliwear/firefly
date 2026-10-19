"""PG.4 touch electrode: slightly taller capsule at the unchanged center."""
def apply_board(board):
    import pcbnew as k
    f = next(f for f in board.GetFootprints() if f.GetReference() == 'E1')
    f.SetFPIDAsString('FireFLY:Touch_1.5x1.7')
    for p in f.Pads():
        p.SetSize(k.VECTOR2I(k.FromMM(1.5), k.FromMM(1.7)))
        p.SetShape(k.PAD_SHAPE_OVAL)
    for g in f.GraphicalItems():
        if g.GetClass() == 'PCB_SHAPE' and g.GetShape() == k.SHAPE_T_CIRCLE:
            g.SetEnd(f.GetPosition() + k.VECTOR2I(k.FromMM(.65), 0))
