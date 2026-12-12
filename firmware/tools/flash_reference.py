#!/usr/bin/env python3
"""Flash one identity-checked regulated reference board using factory ISP."""
import argparse,datetime,hashlib,json,pathlib,subprocess,time
from enter_bootloader import request_factory
ROOT=pathlib.Path(__file__).resolve().parents[2]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',required=True,type=pathlib.Path)
    p.add_argument('--uid',required=True,help='Factory ISP UID with dash separators')
    p.add_argument('--recover',action='store_true',help='Request factory recovery through USB')
    p.add_argument('--wait-seconds',type=float,default=15)
    a=p.parse_args();out=a.build.resolve();image=out/'factory-combined.bin'
    report=json.loads((out/'build-report.json').read_text())
    if report.get('profile')!='reference-3v3':raise SystemExit('Expected the regulated reference-board profile')
    data=image.read_bytes();sha=hashlib.sha256(data).hexdigest()
    if len(data)!=63488 or sha!=report['sha256'][image.name]:raise SystemExit('Image size/hash does not match its build report')
    tool=ROOT/'.build/wchisp'
    def identify():
        try:
            q=subprocess.run([str(tool),'info'],capture_output=True,text=True,timeout=5)
            return q.returncode,q.stdout+q.stderr
        except subprocess.TimeoutExpired:return 1,'ISP query timed out'
    result,info=identify()
    if result and a.recover:
        request_factory(a.uid)
        print('Requested factory recovery',flush=True)
    start=time.monotonic()
    while result and time.monotonic()-start<a.wait_seconds:
        result,info=identify()
        if result:time.sleep(.15)
    if result:raise SystemExit('Factory ISP did not appear; no write')
    if 'CH32X035F8U6' not in info or ('Chip UID: '+a.uid.upper()) not in info:
        raise SystemExit('Different chip/UID detected; no write')
    if image.read_bytes()!=data:raise SystemExit('Prepared image changed; no write')
    print(info,flush=True)
    q=subprocess.run([str(tool),'flash',str(image)],capture_output=True,text=True,timeout=40)
    log=info+'\n'+q.stdout+q.stderr;(out/'flash-session.txt').write_text(log)
    print(q.stdout+q.stderr,flush=True)
    if q.returncode or 'Verify OK' not in q.stdout+q.stderr:raise SystemExit('Factory flash/readback did not pass')
    (out/'flash-result.json').write_text(json.dumps({'uid':a.uid,'sha256':sha,'verified':True,
        'flashed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\n')
if __name__=='__main__':main()
