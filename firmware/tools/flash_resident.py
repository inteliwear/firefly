#!/usr/bin/env python3
"""Install a profile- and UID-checked UF2 resident through the WCH factory loader."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

ROOT=Path(__file__).resolve().parents[2]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build',required=True,type=Path)
    parser.add_argument('--profile',required=True,choices=['firefly','reference-3v3','pg4'])
    parser.add_argument('--uid',required=True,help='Eight-byte factory chip UID, separated by dashes')
    parser.add_argument('--wait-seconds',type=float,default=0,help='Wait for a fresh factory-loader connection before flashing once')
    args=parser.parse_args()
    if not 0<=args.wait_seconds<=600:parser.error('--wait-seconds must be between 0 and 600')
    uid=args.uid.upper()
    if not re.fullmatch(r'[0-9A-F]{2}(?:-[0-9A-F]{2}){7}',uid):parser.error('Use the exact Chip UID printed by wchisp info')
    directory=args.build.resolve();image=directory/'resident.bin'
    report=json.loads((directory/'build-report.json').read_text());data=image.read_bytes()
    if report.get('profile')!=args.profile:raise SystemExit('Firmware profile does not match the selected PCB')
    if not 0x440<=len(data)<=24576 or hashlib.sha256(data).hexdigest()!=report['sha256']['resident.bin']:
        raise SystemExit('Resident image size/checksum does not match its build report')
    tool=ROOT/'.build/wchisp'
    deadline=time.monotonic()+args.wait_seconds
    if args.wait_seconds:print('Waiting for factory loader. Hold BOOT while connecting USB, then release BOOT. Battery disconnected.',flush=True)
    while True:
        try:
            probe=subprocess.run([str(tool),'info'],capture_output=True,text=True,timeout=5)
        except subprocess.TimeoutExpired:
            raise SystemExit('Factory query timed out; no write. Reconnect before retrying.')
        info=probe.stdout+probe.stderr
        if probe.returncode==0:break
        # Only retry absence. Protocol failures and flash failures are never retried.
        if 'No WCH ISP USB device found' not in info or time.monotonic()>=deadline:
            raise SystemExit('Factory loader did not become available; no write\n'+info)
        time.sleep(min(.1,max(0,deadline-time.monotonic())))
    if 'CH32X035F8U6' not in info or ('Chip UID: '+uid) not in info:
        raise SystemExit('Factory chip/UID does not match; no flash write\n'+info)
    # ioreg counts factory-loader devices on this macOS bring-up host. Never let
    # wchisp's first-device default choose among multiple factory-loader boards.
    if __import__('sys').platform=='darwin':
        import plistlib
        tree=plistlib.loads(subprocess.check_output(['ioreg','-p','IOUSB','-a','-l']))
        matches=[]
        def walk(node):
            if isinstance(node,list):
                for child in node:walk(child)
            elif isinstance(node,dict):
                if node.get('idVendor') in (0x4348,0x1a86) and node.get('idProduct')==0x55e0:matches.append(node)
                for value in node.values():
                    if isinstance(value,(dict,list)):walk(value)
        walk(tree)
        if len(matches)!=1:raise SystemExit('Connect exactly one WCH factory-loader board; found '+str(len(matches)))
    if image.read_bytes()!=data:raise SystemExit('Prepared firmware changed; no write')
    print('Matching CH32X035 found. Flashing the prepared '+args.profile+' resident now...',flush=True)
    # Separate verification from reset: macOS can lose the ISP handle immediately
    # on reset, even when flash and readback completed successfully.
    result=subprocess.run([str(tool),'flash','--no-reset',str(image)],capture_output=True,text=True,timeout=45)
    log=info+'\n'+result.stdout+result.stderr
    timestamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    previous=directory/'resident-flash-session.txt'
    if previous.exists():previous.rename(directory/('resident-flash-session-'+timestamp+'.txt'))
    (directory/'resident-flash-session.txt').write_text(log);print(log)
    if result.returncode or 'Verify OK' not in log:raise SystemExit('Resident flash/readback did not pass')
    reset_status='requested'
    try:
        reset=subprocess.run([str(tool),'reset'],capture_output=True,text=True,timeout=3)
        (directory/'resident-reset-session.txt').write_text(reset.stdout+reset.stderr)
        if reset.returncode:reset_status='USB handle closed or reset failed; check runtime enumeration'
    except subprocess.TimeoutExpired:
        reset_status='reset command timed out; check runtime enumeration'
    (directory/'resident-flash-result.json').write_text(json.dumps({'profile':args.profile,'uid':uid,
        'sha256':hashlib.sha256(data).hexdigest(),'verified':True,'reset':reset_status,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\n')
    print('Resident verified. Next: mount FIREFLY and upload an Arduino UF2 sketch.')

if __name__=='__main__':main()
