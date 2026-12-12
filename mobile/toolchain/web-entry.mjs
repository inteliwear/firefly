import { factoryCommand, toUF2 } from '../shared/toolchain/compiler.mjs';
const decode = value=>Uint8Array.from(atob(value),c=>c.charCodeAt(0));
function validate(bytes) {
  if(!bytes.length || bytes.length%512 || bytes.length>151*512)throw new Error('Invalid application UF2 length');
  const size=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength).getUint32(40,true);
  if(size<64 || size>38656 || Math.ceil(size/256)!==bytes.length/512)throw new Error('Invalid application size');
  const image=new Uint8Array(size);
  for(let i=0;i<bytes.length/512;i++)image.set(bytes.subarray(i*512+32,i*512+32+Math.min(256,size-i*256)),i*256);
  const canonical=toUF2(image);
  if(canonical.length!==bytes.length || canonical.some((b,i)=>b!==bytes[i]))throw new Error('Damaged or wrong-family application UF2');
}
function download(data,name) {
  const url=URL.createObjectURL(new Blob([data],{type:'application/octet-stream'}));
  const link=document.createElement('a');link.href=url;link.download=name;link.click();
  setTimeout(()=>URL.revokeObjectURL(url),60000);
  return {status:'exported',detail:'UF2 downloaded. Copy it to the FIREFLY USB drive. Saving a file does not verify installation.'};
}
async function deviceFor(serial) {
  const matches=(await navigator.usb.getDevices()).filter(d=>d.vendorId===0x1209 && d.productId===1 && d.serialNumber===serial && d.manufacturerName==='FireFLY' && d.productName==='FireFLY Runtime');
  if(matches.length!==1)throw new Error('Select exactly one connected FireFLY runtime board');
  const device=matches[0];await device.open();
  if(!device.configuration)await device.selectConfiguration(1);
  return device;
}
async function upload(serial,bytes) {
  validate(bytes);
  const device=await deviceFor(serial);let claimed=false,tag=0;
  try {
    try { await device.claimInterface(2);claimed=true; }
    catch { throw new Error('The system owns the USB disk interface. Download the UF2 and copy it to the mounted FIREFLY drive, or use Android direct USB.'); }
    const write=async data=>{const r=await device.transferOut(3,data);if(r.status!=='ok'||r.bytesWritten!==data.length)throw new Error('USB write failed; reconnect before retrying');};
    const read=async size=>{const r=await device.transferIn(3,size);if(r.status!=='ok'||r.data?.byteLength!==size)throw new Error('USB read failed; reconnect before retrying');return new Uint8Array(r.data.buffer,r.data.byteOffset,r.data.byteLength);};
    const command=async(cdb,payload,size=0)=>{
      const cbw=new Uint8Array(31),v=new DataView(cbw.buffer),current=++tag;
      v.setUint32(0,0x43425355,true);v.setUint32(4,current,true);v.setUint32(8,payload?.length||size,true);cbw[12]=payload?0:0x80;cbw[14]=cdb.length;cbw.set(cdb,15);
      await write(cbw);let data;
      if(payload)await write(payload);else if(size)data=await read(size);
      const csw=await read(13),s=new DataView(csw.buffer,csw.byteOffset,csw.byteLength);
      if(s.getUint32(0,true)!==0x53425355||s.getUint32(4,true)!==current||s.getUint32(8,true)!==0||csw[12]!==0)throw new Error('USB command failed; reconnect before retrying');
      return data;
    };
    const inquiry=await command([0x12,0,0,0,36,0],null,36);
    const text=new TextDecoder();
    if(text.decode(inquiry.subarray(8,16))!=='FireFLY '||text.decode(inquiry.subarray(16,32))!=='Resident UF2    ')throw new Error('Unexpected disk identity');
    const cap=await command([0x25,0,0,0,0,0,0,0,0,0],null,8),capacity=new DataView(cap.buffer,cap.byteOffset,cap.byteLength);
    if(capacity.getUint32(0)!==8191||capacity.getUint32(4)!==512)throw new Error('Unexpected disk capacity');
    for(let i=0;i<bytes.length;i+=512)await command([0x2A,0,0,0,0,29,0,0,1,0],bytes.subarray(i,i+512));
    return {status:'transferred',verified:false,detail:'All USB writes acknowledged. Check the running sketch; flash readback was not performed.'};
  } finally { if(claimed)await device.releaseInterface(2).catch(()=>{});await device.close().catch(()=>{}); }
}
globalThis.FireflyWeb = {
  async call(method,args={}) {
    switch(method) {
      case 'info': return {platform:'web',directUsb:!!navigator.usb};
      case 'export': {const bytes=decode(args.base64);validate(bytes);return download(bytes,'Sketch.uf2');}
      case 'exportFactory': return download(factoryCommand(),'FACTORY.UF2');
      case 'usbList': {
        if(!navigator.usb)throw new Error('This browser does not expose WebUSB. Export the UF2 and use Files to copy it to FIREFLY.');
        let devices=(await navigator.usb.getDevices()).filter(d=>d.vendorId===0x1209&&d.productId===1);
        if(!devices.length)devices=[await navigator.usb.requestDevice({filters:[{vendorId:0x1209,productId:1}]})];
        return {devices:devices.map(d=>({id:d.serialNumber,serial:d.serialNumber,name:d.productName||'FireFLY Runtime'}))};
      }
      case 'usbUpload': return upload(args.serial,decode(args.base64));
      case 'usbFactory': {
        const device=await deviceFor(args.serial);
        try {
          const result=await device.controlTransferOut({requestType:'vendor',recipient:'device',request:0x44,value:0,index:0},new Uint8Array());
          if(result.status!=='ok')throw new Error('Factory request failed');
          return {status:'requested'};
        } finally { await device.close().catch(()=>{}); }
      }
      case 'agentHttp': {
        const url=new URL(args.endpoint);
        if(!['https:','http:'].includes(url.protocol)||url.username||url.password||url.search||url.hash)throw new Error('Use a Chat Completions HTTP(S) endpoint URL without credentials or query parameters');
        const response=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json',...(args.apiKey?{Authorization:'Bearer '+args.apiKey}:{})},body:JSON.stringify(args.body),credentials:'omit',redirect:'error'});
        if(!response.ok)throw new Error('AI endpoint returned HTTP '+response.status);
        return response.json();
      }
      default: throw new Error('Unknown browser action');
    }
  }
};
if(!window.FireflyNative&&!window.webkit?.messageHandlers?.firefly&&'serviceWorker' in navigator) {
  window.addEventListener('load',()=>{
    const status=document.getElementById('offlineStatus');if(status)status.textContent='CACHING OFFLINE TOOLS…';
    navigator.serviceWorker.register('service-worker.js').then(()=>navigator.serviceWorker.ready).then(()=>{if(status)status.textContent='OFFLINE READY';}).catch(()=>{if(status)status.textContent='BROWSER COMPILER · CACHE UNAVAILABLE';});
  });
}
