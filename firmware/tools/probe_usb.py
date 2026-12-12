#!/usr/bin/env python3
"""Read-only USB diagnostics for the reference-board runtime build."""
import argparse,json,pathlib,struct,time
import usb.core,usb.util,usb.backend.libusb1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--uid',required=True)
    p.add_argument('--image',type=pathlib.Path,default=pathlib.Path('.build/firefly-runtime/FIREFLY.img'))
    p.add_argument('--output',type=pathlib.Path,required=True)
    p.add_argument('--iterations',type=int,default=100)
    a=p.parse_args()
    backend=usb.backend.libusb1.get_backend(find_library=lambda _: '/opt/homebrew/lib/libusb-1.0.dylib')
    devices=list(usb.core.find(find_all=True,idVendor=0x1209,idProduct=1,backend=backend))
    matches=[d for d in devices if usb.util.get_string(d,d.iSerialNumber)==a.uid]
    if len(matches)!=1:raise SystemExit('Expected exactly one matching reference board')
    d=matches[0];results={'uid':a.uid,'pattern_checks':0,'sector_checks':0,'failures':[]}
    def read(request,value=0,index=0,length=512):
        return bytes(d.ctrl_transfer(0xC0,request,value,index,length,timeout=1500))
    def status():
        data=read(0x40,length=64)
        if len(data)!=64:raise RuntimeError('Diagnostic status has wrong length')
        fields=['magic','ticks','update_state','received','total','error','app_valid','core_hz','usb_mis_st','usb_int_fg','systick_control','systick_count','systick_compare','ahb_clocks','pfic_control','cpu_idle_allowed']
        value=dict(zip(fields,struct.unpack('<16I',data)))
        if value['magic']!=0x31444746:raise RuntimeError('Diagnostic build not installed')
        return value
    try:
        results['before']=status();print('Status:',results['before'],flush=True)
        image=a.image.read_bytes()
        for i in range(a.iterations):
            n=[1,31,63,64,65,128,256,512][i%8];offset=i*17
            actual=read(0x42,index=offset,length=n)
            expected=bytes(((j+offset)*73+19)&255 for j in range(n))
            results['pattern_checks']+=1
            if actual!=expected:results['failures'].append({'kind':'pattern','iteration':i,'length':n,'actual_hex':actual.hex()})
            lba=[0,1,8,15,17,21,25][i%7]
            actual=read(0x41,value=lba)
            expected=image[lba*512:(lba+1)*512]
            results['sector_checks']+=1
            if actual!=expected:results['failures'].append({'kind':'sector','iteration':i,'lba':lba,'actual_hex':actual.hex()})
        results['after']=status()
    except Exception as e:
        results['error']=str(e)
        raise
    finally:
        usb.util.dispose_resources(d)
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(json.dumps(results,indent=2)+'\n')
        print('Checks:',results['pattern_checks'],results['sector_checks'],'failures:',len(results['failures']),flush=True)
    if results['failures']:raise SystemExit(1)
if __name__=='__main__':main()
