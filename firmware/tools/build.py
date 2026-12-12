#!/usr/bin/env python3
"""Build resident firmware, an Arduino-style application, and the shared WASM simulator."""
import argparse,json,os,pathlib,shutil,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from uf2 import seal,convert,factory_command
REPO=ROOT.parent
CORE=REPO/'arduino/hardware/firefly/ch32'
SDK=CORE/'system/CH32X035'
USB=CORE/'cores/arduino/usb_stack'
def run(args):
    r=subprocess.run([str(a) for a in args],capture_output=True,text=True)
    if r.returncode:print(r.stdout+r.stderr,file=sys.stderr);raise SystemExit(r.returncode)
    return r.stdout
def compiler_path():
    if os.environ.get('WCH_GCC'):return pathlib.Path(os.environ['WCH_GCC'])
    candidates=[REPO/'.build/arduino-data/packages/WCH/tools/riscv-none-embed-gcc/8.2.0/bin/riscv-none-embed-gcc',pathlib.Path.home()/'Library/Arduino15/packages/WCH/tools/riscv-none-embed-gcc/8.2.0/bin/riscv-none-embed-gcc']
    for p in candidates:
        if p.exists():return p
    p=shutil.which('riscv-none-embed-gcc')
    if p:return pathlib.Path(p)
    raise SystemExit('Install WCH compiler with arduino/install.py, or set WCH_GCC to riscv-none-embed-gcc')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sketch',type=pathlib.Path,default=ROOT/'examples/Firefly/Firefly.ino');p.add_argument('--output',type=pathlib.Path,default=REPO/'.build/firefly-runtime');p.add_argument('--no-simulator',action='store_true');p.add_argument('--app-only',action='store_true');p.add_argument('--no-assets',action='store_true');p.add_argument('--profile',choices=['firefly','reference-3v3','pg4'],default='firefly');a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    gcc=compiler_path();prefix=str(gcc).removesuffix('gcc');gpp=prefix+'g++';objcopy=prefix+'objcopy'
    includes=[ROOT/'runtime',SDK/'USER',SDK/'SRC/Core',SDK/'SRC/Debug',SDK/'SRC/Peripheral/inc',USB,USB/'class/msc',USB/'portable/wch']
    flags=['-march=rv32imacxw','-mabi=ilp32','-Os','-g','-ffunction-sections','-fdata-sections','-fno-common','-msmall-data-limit=0','-Wall','-Wextra','-Wno-unused-parameter','-DCH32X035','-DCH32X035F8U6','-DSYSCLK_FREQ_48MHz_HSI=48000000']
    flags += ['-I'+str(i) for i in includes]
    if a.profile=='reference-3v3':flags+=['-DFF_REFERENCE_3V3=1']
    if a.profile=='pg4':flags+=['-DFF_PG4=1']
    sources=[ROOT/'runtime'/s for s in ['startup.S','main.c','usb.c','usb_recovery.c','update.c','disk.c']]
    sources += [SDK/'USER/system_ch32x035.c',SDK/'SRC/Core/core_riscv.c']
    sources += [SDK/'SRC/Peripheral/src'/('ch32x035_'+s+'.c') for s in ['rcc','gpio','exti','pwr','awu','flash','iwdg']]
    sources += [USB/s for s in ['tusb.c','common/tusb_fifo.c','device/usbd.c','class/cdc/cdc_device.c']]
    sources += [ROOT/'vendor/msc_device.c',ROOT/'vendor/dcd_ch32_usbfs.c']
    objects=[]
    resident=out/'resident.elf'
    if not a.app_only:
        for i,src in enumerate(sources):
            obj=out/f'{i}-{src.stem}.o';run([gcc,*flags,'-c',src,'-o',obj]);objects.append(obj)
        run([gcc,*flags,'-nostartfiles','-Wl,--gc-sections','-Wl,-Map,'+str(out/'resident.map'),'-T',ROOT/'runtime/resident.ld',*objects,'--specs=nano.specs','--specs=nosys.specs','-o',resident])
        symbols=run([prefix+'nm','-n',resident])
        writer=[int(line.split()[0],16) for line in symbols.splitlines() if line.endswith(' flash_program_ram')]
        if len(writer)!=1 or not 0x20000000<=writer[0]<0x20002000:
            raise SystemExit('Flash programmer must execute entirely within resident SRAM')
        run([objcopy,'-O','binary',resident,out/'resident.bin'])
    appname=a.sketch.stem
    appflags=['-march=rv32im','-mabi=ilp32','-Os','-g','-fno-exceptions','-fno-rtti','-fno-threadsafe-statics','-fno-use-cxa-atexit','-fno-pic','-ffunction-sections','-fdata-sections','-msmall-data-limit=0','-mno-relax','-Wall','-Wextra','-std=c++14','-I'+str(ROOT/'sdk')]
    sketchobj=out/(appname+'.o');entry=out/'entry.o'
    run([gpp,*appflags,'-x','c++','-c',a.sketch.resolve(),'-o',sketchobj])
    run([gpp,*appflags,'-c',ROOT/'sdk/entry.cpp','-o',entry])
    appelf=out/(appname+'.elf')
    run([gpp,*appflags,'-nostdlib','-Wl,--gc-sections','-Wl,-Map,'+str(out/(appname+'.map')),'-T',ROOT/'sdk/app.ld',entry,sketchobj,'-lgcc','-o',appelf])
    appbin=out/(appname+'.bin');run([objcopy,'-O','binary',appelf,appbin]);data=seal(appbin.read_bytes());appbin.write_bytes(data)
    uf2=out/(appname+'.uf2');uf2.write_bytes(convert(data))
    if a.app_only:
        print(run([prefix+'size',appelf]));print('UF2:',uf2);return
    (out/'FACTORY.UF2').write_bytes(factory_command())
    # Factory installs only the resident; the first user app is delivered through UF2.
    # Combined image includes a committed app for optional one-shot ISP provisioning.
    import zlib,struct,hashlib
    combined=bytearray(b'\xff'*63488);resident_bytes=(out/'resident.bin').read_bytes();combined[:len(resident_bytes)]=resident_bytes
    combined[0x6000:0x6000+len(data)]=data;crc=zlib.crc32(data)&0xffffffff
    struct.pack_into('<4I',combined,0xF700,0x31434D46,len(data),crc,crc^0xffffffff)
    (out/'factory-combined.bin').write_bytes(combined)
    sizes=run([prefix+'size',resident,appelf]);print(sizes)
    dest=ROOT/'simulator/dist';dest.mkdir(exist_ok=True)
    if not a.no_assets:
        for src,name in [(out/'resident.bin','resident.bin'),(out/'FACTORY.UF2','FACTORY.UF2'),(uf2,'demo.uf2'),(appbin,'demo.bin'),(a.sketch,'demo.ino'),(REPO/'reports/castellated-10x10/top.png','board.png')]:shutil.copy2(src,dest/name)
    report={'resident_bytes':len(resident_bytes),'resident_limit':24576,'application_bytes':len(data),'application_capacity':38656,'app_ram_bytes':6144,'shared_stack_bytes':4096,'target':{'firefly':'CH32X035F8U6 castellated ordered revision','reference-3v3':'CH32X035F8U6 regulated 3.3V reference board (USB-only, optional PB12 test LED)','pg4':'CH32X035F8U6 PG.4 TLV71333 GPIO-switched power prototype'}[a.profile],'profile':a.profile,'hardware_tested':False,'sha256':{n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in ['resident.bin','factory-combined.bin',uf2.name,'FACTORY.UF2']}}
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not a.no_assets:(dest/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not a.no_simulator:
        clang=shutil.which('clang',path='/opt/homebrew/opt/llvm/bin:'+os.environ.get('PATH',''))
        run([clang,'--target=wasm32','-O2','-nostdlib','-ffreestanding','-fno-builtin','-I'+str(ROOT/'runtime'),ROOT/'runtime/update.c',ROOT/'runtime/disk.c',ROOT/'simulator/model.c','-Wl,--no-entry','-Wl,--export-all','-Wl,--export-memory','-Wl,-z,stack-size=16384','-Wl,--initial-memory=262144','-Wl,--max-memory=262144','-o',dest/'runtime.wasm'])
    print('Built:',out);print('UF2:',uf2)
if __name__=='__main__':main()
