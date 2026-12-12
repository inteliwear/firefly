#!/usr/bin/env python3
"""Package prebuilt runtime, simulator and reproducible source dependencies."""
import hashlib,json,pathlib,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
REPO=ROOT.parent
BUILD=REPO/'.build/firefly-runtime'
OUT=BUILD/'FireFLY-Runtime-0.2.0-dev.zip'
def add(z,p,arc):
    if p.is_file():z.write(p,arc)
with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    prefix='FireFLY-Runtime-0.2.0-dev/'
    for p in ROOT.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc':add(z,p,prefix+'firmware/'+p.relative_to(ROOT).as_posix())
    for relative in ['arduino/hardware/firefly/ch32/system/CH32X035','arduino/hardware/firefly/ch32/cores/arduino/usb_stack']:
        base=REPO/relative
        for p in base.rglob('*'):
            if p.is_file():add(z,p,prefix+p.relative_to(REPO).as_posix())
    for relative in ['arduino/UPSTREAM.txt','arduino/LICENSE-FireFLY.txt','reports/castellated-10x10/top.png']:
        add(z,REPO/relative,prefix+relative)
    for name in ['resident.elf','resident.bin','factory-combined.bin','Firefly.bin','Firefly.uf2','FACTORY.UF2','build-report.json']:
        add(z,BUILD/name,prefix+'prebuilt/'+name)
    add(z,ROOT/'README.txt',prefix+'README.txt')
with zipfile.ZipFile(OUT) as z:
    assert z.testzip() is None
checksum=hashlib.sha256(OUT.read_bytes()).hexdigest()
OUT.with_suffix('.zip.sha256').write_text(checksum+'  '+OUT.name+'\n')
print(OUT);print(OUT.stat().st_size,'bytes',checksum)
