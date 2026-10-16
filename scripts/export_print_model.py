#!/usr/bin/env python3
"""Make a printable vertical drape of the KiCad assembly (millimetres).

Requires numpy, trimesh and manifold3d. Each nonvertical CAD triangle is
extended to the flat base, then the resulting wedges are unioned. This is
an upper envelope of the exported mesh, with microscopic seam cleanup and
nominal 0.8 mm stock thickness, without a sampled height grid.
"""
from pathlib import Path
import hashlib, json, subprocess
import numpy as np
import trimesh
import manifold3d as m

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / 'hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb'
CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
TEMP = ROOT / '.build/print-model'
OUT = ROOT / 'hardware/exports/FireFLY-draped-no-vias.stl'
TEMP.mkdir(parents=True, exist_ok=True)
OUT.parent.mkdir(parents=True, exist_ok=True)
before = hashlib.sha256(BOARD.read_bytes()).hexdigest()
raw = TEMP / 'FireFLY-assembly.stl'
subprocess.run([CLI, 'pcb', 'export', 'stl', '--force', '--subst-models',
    '--fill-all-vias',
    '--user-origin', '95.25x100mm', '-o', str(raw), str(BOARD)], check=True)
mesh = trimesh.load_mesh(raw, process=False)
bare_raw = TEMP / 'FireFLY-bare.stl'
subprocess.run([CLI, 'pcb', 'export', 'stl', '--force', '--board-only',
    '--fill-all-vias', '--user-origin', '95.25x100mm', '-o', str(bare_raw), str(BOARD)], check=True)
bare = trimesh.load_mesh(bare_raw)
# KiCad excludes copper from the board body; restore nominal stock thickness,
# equally around the dielectric's midplane. Components retain their CAD heights.
bare.vertices[:, 2] = (bare.vertices[:, 2] - bare.bounds[:, 2].mean()) * (0.8 / bare.extents[2]) + bare.bounds[:, 2].mean()
origin = np.minimum(mesh.bounds[0], bare.bounds[0])
triangles = np.concatenate([mesh.triangles, bare.triangles]) - origin
bare.apply_translation(-origin)

prisms = []
seen = set()
for tri in triangles:
    # Vertical faces have zero projected area and add no material to the drape.
    if abs(np.cross(tri[1]-tri[0], tri[2]-tri[0])[2]) < 1e-10:
        continue
    if tri[:, 2].max() < 1e-8:
        continue
    key = tuple(sorted(map(tuple, np.round(tri, 8))))
    if key in seen:
        continue
    seen.add(key)
    base = tri.copy()
    base[:, 2] = 0
    prisms.append(m.Manifold.hull_points(np.vstack([tri, base])))
solid = m.Manifold.batch_boolean(prisms, m.OpType.Add)
assert solid.status() == m.Error.NoError, solid.status()
solid = solid.simplify(0.0001)  # 0.1 micrometre cleanup of coincident CAD seams.
def mesh_from_solid(solid):
    result = solid.to_mesh64()
    return trimesh.Trimesh(vertices=np.asarray(result.vert_properties)[:, :3],
                          faces=np.asarray(result.tri_verts), process=True)
# Some CAD solids touch along a mathematically zero-width edge. Close those
# print-only seams with 2 um vertical strips, preserving the drape property.
seams = 0
for attempt in range(5):
    printable = mesh_from_solid(solid)
    if printable.is_watertight:
        break
    edges, counts = np.unique(printable.edges_sorted, axis=0, return_counts=True)
    repairs = []
    for edge in printable.vertices[edges[counts != 2]]:
        pts = []
        for vertex in edge:
            for dx,dy in [(-.001,-.001),(-.001,.001),(.001,-.001),(.001,.001)]:
                pts.extend([[vertex[0]+dx,vertex[1]+dy,vertex[2]],
                            [vertex[0]+dx,vertex[1]+dy,0]])
        repairs.append(m.Manifold.hull_points(np.array(pts)))
    seams += len(repairs)
    solid = m.Manifold.batch_boolean([solid,*repairs], m.OpType.Add)
assert printable.is_watertight and printable.is_winding_consistent
assert printable.volume > 0
pieces = sorted(solid.decompose(), key=lambda p:p.volume(), reverse=True)
# Discard only sub-0.00001 mm3 export splinters at the curved USB shoulder.
assert all(p.volume() < 1e-5 for p in pieces[1:]), 'Unexpected separate print part'
solid = pieces[0]
printable = mesh_from_solid(solid)
assert printable.is_watertight and len(solid.decompose()) == 1
assert np.allclose(printable.extents[:2], mesh.extents[:2], atol=1e-5)
# Up-facing roof, down-facing flat base, or vertical walls only: no undercuts.
normals = printable.face_normals
bad = (normals[:, 2] < -1e-6) & (printable.triangles[:, :, 2].max(axis=1) > 1e-5)
assert not bad.any(), 'Overhanging underside found'
printable.export(OUT)
# Matching plain stock model for a connector/outline fit check.
bare_solid = solid ^ m.Manifold.cube((float(bare.extents[0]), float(bare.extents[1]), 0.8))
bare_print = mesh_from_solid(bare_solid)
assert bare_print.is_watertight and len(bare_solid.decompose()) == 1
bare_print.export(ROOT / 'hardware/exports/FireFLY-bare-no-vias.stl')
reloaded = trimesh.load_mesh(OUT, process=True)
assert reloaded.is_watertight and reloaded.is_winding_consistent
assert hashlib.sha256(BOARD.read_bytes()).hexdigest() == before
report = {'units': 'mm', 'dimensions': printable.extents.tolist(),
          'triangles': len(printable.faces), 'watertight': True,
          'connected_solids': 1, 'overhangs': 0, 'via_holes': False,
          'source_board_sha256': before,
          'seams_closed': seams, 'seam_half_width_mm': 0.001,
          'method': 'Union of CAD triangles extended to Z=0; nominal 0.8 mm board; 2 um seam repair; no XY scaling.'}
(ROOT / 'reports/print-model-validation.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
print(OUT)
