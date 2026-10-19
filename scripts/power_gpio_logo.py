"""Restore the bottom star after the shortened-USB outline transformation."""
from math import sqrt

STAR_IDS = (
    '23bb24c5-e3c6-4039-9f31-ff3142f9ff7b',
    'b88e64f3-33c7-4696-b9d8-971131ef593a',
    '565b589d-7249-41c8-b5d7-73ac17918b11',
    '59e5816a-dd8b-4214-acff-7e8d08bab4e1',
)

def apply_board(board):
    import pcbnew as k
    cx, cy, radius = 100.85, 97.65, .64
    diagonal = radius / sqrt(2)
    axes = [(radius, 0), (diagonal, diagonal), (0, radius), (-diagonal, diagonal)]
    shapes = {g.m_Uuid.AsString(): g for g in board.GetDrawings()}
    for uid, (dx, dy) in zip(STAR_IDS, axes):
        shape = shapes[uid]
        assert shape.GetLayer() == k.B_SilkS
        shape.SetStart(k.VECTOR2I(k.FromMM(cx-dx), k.FromMM(cy-dy)))
        shape.SetEnd(k.VECTOR2I(k.FromMM(cx+dx), k.FromMM(cy+dy)))
        shape.SetWidth(k.FromMM(.192))
