#!/usr/bin/env python3
"""Package the same fully local app for any static HTTPS host or localhost."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'mobile/shared'
OUT=ROOT/'.build/mobile/web'


def main():
    subprocess.run(['python3',str(ROOT/'mobile/tools/prepare_toolchain.py'),'--check'],check=True)
    if OUT.exists():shutil.rmtree(OUT)
    shutil.copytree(SOURCE,OUT)
    files=sorted(p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file() and p.name!='service-worker.js')
    version=hashlib.sha256(''.join(n+hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in files).encode()).hexdigest()[:16]
    script="const CACHE='firefly-studio-local-"+version+"';\nconst ASSETS="+json.dumps(['./'+n for n in files])+";\n"+'''
self.addEventListener('install',event=>event.waitUntil((async()=>{const cache=await caches.open(CACHE);await cache.addAll(ASSETS);await self.skipWaiting();})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{for(const name of await caches.keys())if(name.startsWith('firefly-studio-local-')&&name!==CACHE)await caches.delete(name);await self.clients.claim();})()));
self.addEventListener('fetch',event=>{
 if(event.request.method!=='GET'||new URL(event.request.url).origin!==self.location.origin)return;
 event.respondWith((async()=>{const cache=await caches.open(CACHE);const hit=await cache.match(event.request,{ignoreSearch:true});if(hit)return hit;if(event.request.mode==='navigate'){const index=await cache.match(new URL('index.html',self.registration.scope));if(index)return index;}return fetch(event.request);})());
});
'''
    (OUT/'service-worker.js').write_text(script)
    (OUT/'web-build.json').write_text(json.dumps({'version':version,'localCompiler':True,'remoteBuildServer':False,'bytes':sum((OUT/n).stat().st_size for n in files)},indent=2)+'\n')
    print('Static web app:',OUT)
    print('Preview: python3 -m http.server 8782 --bind 127.0.0.1 --directory '+str(OUT))


if __name__=='__main__':main()
