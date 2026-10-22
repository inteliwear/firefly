#!/usr/bin/env python3
"""Export the current KiCad assembly for the website's interactive viewer."""
from pathlib import Path
import argparse
import json
import shutil
import re
import math
import struct
import subprocess
import hashlib

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--kicad-cli', default=shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
parser.add_argument('--kicad-python', default='/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3')
parser.add_argument('--output', type=Path, default=ROOT / 'website/dist/assets/FireFLY.glb',
                    help='Output GLB path; defaults to the website viewer asset')
parser.add_argument('--board', type=Path, default=ROOT / 'hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb')
args = parser.parse_args()
output = args.output.resolve()
output.parent.mkdir(parents=True, exist_ok=True)
board = args.board.resolve()
before = hashlib.sha256(board.read_bytes()).digest()
preview = ROOT / '.build/web-model/FireFLY-preview.kicad_pcb'
preview.parent.mkdir(parents=True, exist_ok=True)
shutil.copytree(ROOT / 'hardware/models', preview.parent / 'models', dirs_exist_ok=True)
# Omit drill holes only in this presentation copy. The manufacturing PCB is
# never saved by this process and retains every electrically necessary via.
subprocess.run([args.kicad_python, '-c', '''
import pcbnew as k, wx, sys, os
app = wx.AppConsole()
b = k.LoadBoard(sys.argv[1])
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
for via in vias: b.RemoveNative(via)
k.SaveBoard(sys.argv[2], b)
print('Presentation-only via holes omitted:', len(vias), flush=True)
os._exit(0)
''', str(board), str(preview)], check=True)
preview.write_text(preview.read_text().replace('${KIPRJMOD}', str(board.parent)))
subprocess.run([args.kicad_cli, 'pcb', 'export', 'glb', '--force', '--subst-models',
    '--include-tracks', '--include-pads', '--include-zones', '--include-silkscreen',
    '--include-soldermask', '--user-origin', '100x100mm',
    '-o', str(output), str(preview)], check=True)
assert hashlib.sha256(board.read_bytes()).digest() == before, 'Manufacturing board changed'
# KiCad's STEP component export omits PBR defaults. glTF defaults metallic to 1,
# which turns plastic and ceramic component bodies into metal. Preserve colors
# and all explicit PCB material settings while giving those bodies a matte finish.
data = output.read_bytes()
magic, version, total = struct.unpack_from('<4sII', data)
assert magic == b'glTF' and version == 2 and total == len(data)
length, kind = struct.unpack_from('<I4s', data, 12)
assert kind == b'JSON'
scene = json.loads(data[20:20+length])
for material in scene.get('materials', []):
    pbr = material.setdefault('pbrMetallicRoughness', {})
    if 'metallicFactor' not in pbr:
        pbr['metallicFactor'] = 0.0
        pbr['roughnessFactor'] = 0.6
# Custom STEP compounds lose their face colors on export. Restore the colors
# from the matching, checked-in WRL model by matching each exported face to the
# source solid's bounds. Geometry and component placements are untouched.
def numbers(text):
    return [float(value) for value in re.findall(r"[-+]?(?:\d*\.)?\d+(?:[eE][-+]?\d+)?", text)]

def model_solids(filename):
    solids = []
    for line in (ROOT / 'hardware/models' / filename).read_text().splitlines():
        match = re.search(r'diffuseColor ([^}]+?)(?:specularColor|})', line)
        if not match:
            continue
        color = numbers(match[1])[:3]
        if 'geometry Box' in line:
            center = numbers(re.search(r'translation (.*?) children', line)[1])
            size = numbers(re.search(r'Box { size (.*?) }', line)[1])
            low = [center[i]-size[i]/2 for i in range(3)]
            high = [center[i]+size[i]/2 for i in range(3)]
        else:
            values = numbers(re.search(r'point \[([^]]+)\]', line)[1])
            points = list(zip(values[::3], values[1::3], values[2::3]))
            low = [min(p[i] for p in points) for i in range(3)]
            high = [max(p[i] for p in points) for i in range(3)]
        # WRL coordinates are in KiCad's 0.1-inch units, Z-up. glTF is metres, Y-up.
        a = [low[0]*.00254, low[2]*.00254, -high[1]*.00254]
        b = [high[0]*.00254, high[2]*.00254, -low[1]*.00254]
        solids.append((a, b, color))
    return solids

sources = {'U1': 'CH32X035F8U6-QFN20.wrl', 'SW1': 'GT-TC194A-2p5x1p6x0p55.wrl',
           'D1': 'WS2816A-1313-5P.wrl', 'D2': 'WS2816A-1313-5P.wrl'}
material_cache = {}
restored = 0
for node in scene['nodes']:
    if node.get('name') not in sources:
        continue
    solids = model_solids(sources[node['name']])
    for child in node['children']:
        mesh = scene['meshes'][scene['nodes'][child]['mesh']]
        for primitive in mesh['primitives']:
            if 'material' in primitive:
                continue
            bounds = scene['accessors'][primitive['attributes']['POSITION']]
            low, high = bounds['min'], bounds['max']
            matches = [(math.prod(b[i]-a[i] for i in range(3)), color)
                       for a,b,color in solids
                       if all(low[i]>=a[i]-2e-7 and high[i]<=b[i]+2e-7 for i in range(3))]
            assert matches, (node['name'], low, high)
            color = tuple(min(matches, key=lambda m:m[0])[1])
            if color not in material_cache:
                linear = [c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in color]
                metal = color in ((.65,.67,.7),(.68,.69,.7),(.7,.7,.68))
                material_cache[color] = len(scene['materials'])
                scene['materials'].append({'name':'WRL_'+str(len(material_cache)),
                    'pbrMetallicRoughness':{'baseColorFactor':linear+[1],
                    'metallicFactor':.75 if metal else 0, 'roughnessFactor':.4 if metal else .6}})
            primitive['material'] = material_cache[color]
            restored += 1
print('Restored component face colors:', restored)

encoded = json.dumps(scene, separators=(',', ':')).encode()
encoded += b' ' * (-len(encoded) % 4)
tail = data[20+length:]
output.write_bytes(struct.pack('<4sII', b'glTF', 2, 20+len(encoded)+len(tail)) +
                   struct.pack('<I4s', len(encoded), b'JSON') + encoded + tail)
print('Presentation model:', output, output.stat().st_size, 'bytes')
