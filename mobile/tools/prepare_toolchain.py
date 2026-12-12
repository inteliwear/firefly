#!/usr/bin/env python3
"""Pack the SDK and worker; optionally fetch the pinned compiler during app development."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
MOBILE=ROOT/'mobile'
OUT=MOBILE/'shared/toolchain'
WASM_SHA='9f2b92d7a4cb859a12368c202f435990305853c153e3bbdb8af75cebc0c47d92'
WASM_URL='https://mokxi.com/toolchain/clang-rv32-v1/clang.wasm'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fetch',action='store_true',help='Download missing compiler; never used at app runtime')
    p.add_argument('--check',action='store_true',help='Verify packaged assets and SDK freshness without changing them')
    args=p.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    wasm=OUT/'clang.wasm'
    if not wasm.exists() and args.fetch:
        temporary=OUT/'clang.download'
        urllib.request.urlretrieve(WASM_URL,temporary)
        if hashlib.sha256(temporary.read_bytes()).hexdigest()!=WASM_SHA:
            temporary.unlink();raise SystemExit('Compiler download checksum mismatch')
        temporary.rename(wasm)
    if not wasm.exists() or hashlib.sha256(wasm.read_bytes()).hexdigest()!=WASM_SHA:
        raise SystemExit('Missing or damaged bundled compiler; run prepare_toolchain.py --fetch')
    files=json.loads((MOBILE/'toolchain/resource-headers.json').read_text())
    for source,path in [('firmware/sdk/Arduino.h','/project/Arduino.h'),('firmware/runtime/abi.h','/runtime/abi.h'),
                        ('firmware/sdk/entry.cpp','/project/entry.cpp'),('firmware/sdk/app.ld','/project/app.ld')]:
        files[path]=(ROOT/source).read_text()
    sdk=(json.dumps({'abi':1,'files':files},indent=2)+'\n').encode()
    sources={str(path.relative_to(MOBILE)):hashlib.sha256(path.read_bytes()).hexdigest() for path in [MOBILE/'toolchain/worker-entry.mjs',MOBILE/'toolchain/web-entry.mjs',OUT/'compiler.mjs',*sorted((OUT/'wasi').glob('*.js'))]}
    if args.check:
        if (OUT/'sdk.json').read_bytes()!=sdk:raise SystemExit('Bundled SDK is stale; run prepare_toolchain.py')
        manifest=json.loads((OUT/'manifest.json').read_text())
        if manifest.get('sources')!=sources:raise SystemExit('Worker source changed; run prepare_toolchain.py')
        for name,expected in manifest['assets'].items():
            if hashlib.sha256((OUT/name).read_bytes()).hexdigest()!=expected['sha256']:raise SystemExit('Damaged bundled asset: '+name)
        print('Bundled local toolchain verified');return
    (OUT/'sdk.json').write_bytes(sdk)
    shutil.copy2(MOBILE/'toolchain/NOTICE.txt',OUT/'NOTICE.txt')
    esbuild=MOBILE/'node_modules/.bin/esbuild'
    if not esbuild.exists():
        esbuild=ROOT/'.build/mobile/wasm-toolchain/pack/node_modules/.bin/esbuild'
    if not esbuild.exists():raise SystemExit('Run npm install --prefix mobile (development bundler only)')
    subprocess.run([str(esbuild),str(MOBILE/'toolchain/worker-entry.mjs'),'--bundle','--format=iife','--target=es2020',
                    '--outfile='+str(MOBILE/'shared/compiler-worker.js'),'--legal-comments=inline'],check=True)
    subprocess.run([str(esbuild),str(MOBILE/'toolchain/web-entry.mjs'),'--bundle','--format=iife','--target=es2020',
                    '--outfile='+str(MOBILE/'shared/browser-platform.js'),'--legal-comments=inline'],check=True)
    assets={name:{'bytes':(OUT/name).stat().st_size,'sha256':hashlib.sha256((OUT/name).read_bytes()).hexdigest()}
            for name in ['clang.wasm','sdk.json','builtins.a']}
    (OUT/'manifest.json').write_text(json.dumps({'version':1,'compiler':'Clang 22.1.0','target':'riscv32-unknown-elf / RV32IM',
        'source':WASM_URL,'sourceCommit':'97196c8eeb1d495fa43bb8af2fb26af5ef5b89fb','wasiShim':'0.4.2','assets':assets,'sources':sources},indent=2)+'\n')
    print('Packed local compiler, SDK and worker')


if __name__=='__main__':main()
