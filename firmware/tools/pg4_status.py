#!/usr/bin/env python3
"""Read PG.4 update/reset diagnostics without claiming a USB interface."""
import argparse,json,struct
from pathlib import Path

def read(uid,leds=False):
    import usb.core,usb.util,usb.backend.libusb1
    backend=usb.backend.libusb1.get_backend(find_library=lambda _:'/opt/homebrew/lib/libusb-1.0.dylib')
    devices=list(usb.core.find(find_all=True,idVendor=0x1209,idProduct=1,backend=backend))
    matched=[]
    for device in devices:
        if usb.util.get_string(device,device.iSerialNumber)==uid:matched.append(device)
        else:usb.util.dispose_resources(device)
    if len(matched)!=1:raise RuntimeError('Expected exactly one matching FireFLY runtime')
    device=matched[0]
    try:
        if leds:
            raw=bytes(device.ctrl_transfer(0xC0,0x49,0,0,40,timeout=2000))
            values=struct.unpack('<10I',raw)
            keys=['frames','ticks','red','green','blue']
            return {'leds':[dict(zip(keys,values[i:i+5])) for i in (0,5)]}
        raw=bytes(device.ctrl_transfer(0xC0,0x40,0,0,80,timeout=2000))
        values=struct.unpack('<20I',raw)
        if values[0]!=0x34475046:raise RuntimeError('PG.4 diagnostics are not installed')
        keys=['magic','ticks','update_state','received','total','error','app_valid','core_hz','usb_power','gpioa_in','gpioa_out','gpiob_out','reset_flags','usb_status','usb_flags','last_update_ms','fault_marker','fault_cause','fault_pc','fault_address']
        return dict(zip(keys,values))
    finally:usb.util.dispose_resources(device)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--uid',required=True);parser.add_argument('--output',type=Path);parser.add_argument('--leds',action='store_true',help='Read completed LED-frame counters and colors');args=parser.parse_args()
    value=read(args.uid,args.leds);text=json.dumps(value,indent=2)+'\n'
    if args.output:args.output.write_text(text)
    print(text)
