#!/usr/bin/env python3
"""Rebuild the bundled freestanding RV32IM compiler runtime from vendored LLVM sources."""
import argparse, pathlib, re, shutil, subprocess
ROOT=pathlib.Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--clang',default='/opt/homebrew/opt/llvm/bin/clang')
a=p.parse_args()
compiler=pathlib.Path(a.clang)
source=ROOT/'mobile/toolchain/compiler-rt'
text=(source/'CMakeLists.txt').read_text().split('set(GENERIC_SOURCES',1)[1].split(')',1)[0]
exclude={'apple_versioning.c','os_version_check.c','trampoline_setup.c','divdc3.c','divsc3.c','muldc3.c','mulsc3.c'}
files=[source/name for name in re.findall(r'\b[\w_]+\.c',text) if name not in exclude]+[ROOT/'mobile/toolchain/memory.c']
out=ROOT/'.build/mobile/builtins'
if out.exists():shutil.rmtree(out)
out.mkdir(parents=True)
for file in files:
 subprocess.run([str(compiler),'--target=riscv32-unknown-elf','-march=rv32im','-mabi=ilp32','-O2','-ffreestanding','-fno-builtin','-fvisibility=hidden','-ffunction-sections','-fdata-sections','-msmall-data-limit=0','-mno-relax','-c',str(file),'-o',str(out/(file.name+'.o'))],check=True)
subprocess.run([str(compiler.with_name('llvm-ar')),'rcs',str(ROOT/'mobile/shared/toolchain/builtins.a'),*map(str,sorted(out.glob('*.o')))],check=True)
print('Built freestanding RV32IM compiler runtime')
