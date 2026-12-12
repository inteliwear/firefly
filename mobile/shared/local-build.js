'use strict';
globalThis.FireflyBuild = (() => {
  let worker,seq=0,active;
  function stop(error) {
    worker?.terminate();worker=null;
    if(active){clearTimeout(active.timer);active.reject(error);active=null;}
  }
  return {
    async sdk() { const response=await fetch('toolchain/sdk.json');if(!response.ok)throw new Error('Bundled SDK is missing');return (await response.json()).files['/project/Arduino.h']; },
    build(source,profile,progress=()=>{}) {
      if(active)return Promise.reject(new Error('A local build is already running'));
      if(!worker) {
        worker=new Worker('compiler-worker.js');
        worker.onerror=event=>stop(new Error(event.message || 'Local compiler worker failed'));
        worker.onmessage=({data})=>{
          if(!active)return;
          if(data.progress){active.progress(data.progress);return;}
          if(data.id!==active.id)return;
          const request=active;active=null;clearTimeout(request.timer);
          data.error?request.reject(new Error(data.error)):request.resolve(data.result);
        };
      }
      return new Promise((resolve,reject)=>{
        const id=++seq;
        active={id,resolve,reject,progress,timer:setTimeout(()=>stop(new Error('Local build timed out; the compiler worker was stopped')),90000)};
        worker.postMessage({id,source,profile});
      });
    },
    cancel() { stop(new Error('Build cancelled')); }
  };
})();
