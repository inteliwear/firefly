// SPDX-License-Identifier: MIT
import {RV32} from './cpu.js';
const $=s=>document.querySelector(s),decoder=new TextDecoder(),encoder=new TextEncoder();
let m,cpu,flash,now=0,sleepUntil=0,forever=false,usb=true,suspended=false,battery=3,uploading=false,cancel=false,recovery=false;
let led=[[0,0,0],[0,0,0]],inputPins=Array(8).fill(0),outputPins=Array(8).fill(0),pinModes=Array(8).fill(0),serialIn=[],last=performance.now();
let wakePins=Array(8).fill(0);
let serialLine='';
const states=['Idle','Receiving','Verified','Upload failed'];
function log(s){const p=$('#console');p.textContent+=`[${(now/1000).toFixed(2).padStart(7)}] ${s}\n`;if(p.textContent.length>18000)p.textContent=p.textContent.slice(-14000);p.scrollTop=p.scrollHeight;}
function api(i,args,c){const[a,b,d,e]=args;
 switch(i){case 0:return now|0;case 1:if(a>=0&&a<8){pinModes[a]=b;if(b===2)inputPins[a]=1;if(b===3)inputPins[a]=0;}break;case 2:if(a>=0&&a<8)outputPins[a]=!!b;break;case 3:return a>=0&&a<8?(pinModes[a]===1?outputPins[a]:inputPins[a]):-1;
 case 4:if(a===0||a===1)led[a]=[b&255,d&255,e&255];break;
 case 5:forever=(a>>>0)===0xffffffff;sleepUntil=now+(forever?0:a>>>0);break;
 case 6:return usb?1:0;case 7:return serialIn.length?serialIn.shift():-1;
 case 8:{if(!usb||suspended)return 0;let data=c.bytes(a>>>0,b>>>0);for(let ch of decoder.decode(data)){if(ch==='\n'){log('Serial ← '+serialLine);serialLine='';}else if(ch!=='\r')serialLine+=ch;}if(serialLine.length>1024){log('Serial ← '+serialLine);serialLine='';}return b;}
 case 9:break;
 case 10:if(a>=0&&a<6)wakePins[a]=b;break;
 }return 0;
}
function clearApp(){cpu=null;led=[[0,0,0],[0,0,0]];pinModes.fill(0);outputPins.fill(0);wakePins.fill(0);forever=false;sleepUntil=now;}
function togglePin(p){inputPins[p]^=1;if(wakePins[p]===1||(wakePins[p]===2&&!inputPins[p])||(wakePins[p]===3&&inputPins[p])){forever=false;sleepUntil=now;log(`GPIO wake on ${p===5?'TOUCH':'D'+p}`);}}
function runApp(){
 clearApp();m.sim_clear_pause();if(!m.sim_valid()||recovery){log('Recovery: resident drive available; no application started.');return;}
 try{cpu=new RV32(flash,api);cpu.setup();log(`Application started at 0x${cpu.header[3].toString(16)} · ABI v${cpu.header[1]}`);}catch(e){recover(e.message);}
}
function recover(reason){clearApp();recovery=true;log('Application stopped: '+reason);log('Recovery service remains available. Upload a complete Runtime UF2.');render();}
function render(){
 const factory=!!m.sim_factory(),attached=usb&&!factory,valid=!!m.sim_valid(),state=m.sim_state();
 $('#status').textContent=factory?'Factory bootloader · simulated':uploading?'Updating application':recovery?'Recovery ready':!valid?'Ready for first sketch':!usb?'Battery · low power':suspended?'USB suspended':'Runtime + sketch running';
 $('#power-label').textContent=usb?'USB · ~4.7 V VSYS':`Battery · ${battery.toFixed(1)} V`;
 $('#drive-state').textContent=factory?'Factory ISP · runtime drive disconnected':attached?(suspended?'Host suspended':'FIREFLY mounted'):'USB disconnected';
 $('#drive').classList.toggle('off',!attached);$('#drive-indicator').style.background=attached?'var(--lime)':'#67715f';$('#cable').style.opacity=attached?1:0;
 $('#sleep-note').textContent=factory?'Factory bootloader requested. App preserved. Reset board to return.':!usb?(forever||!cpu?'STOP requested · USB PHY off · voltage detector arms USB wake':'Battery operation · STOP between scheduled loop calls'):suspended?'Host suspended · application paused; USB remains attached':'USB stays mounted while your sketch runs.';
 $('#battery-value').textContent=battery.toFixed(1)+' V';$('#suspend').disabled=!usb;
 $('#progress').max=factory?1:m.sim_total()||1;$('#progress').value=factory?1:m.sim_received();$('#update-count').textContent=factory?'App preserved':`${m.sim_received()} / ${m.sim_total()} blocks`;
 $('#interrupt').disabled=!uploading;$('#demo').disabled=uploading||!attached||suspended;$('#upload').disabled=uploading||!attached||suspended;
 $('#update-label').textContent=factory?'Factory boot command accepted':state===0?'Waiting for firmware':state===1?'Programming application':state===2?'CRC verified · application committed':`Rejected · error ${m.sim_error()|0}`;
 led.forEach((v,i)=>{let el=$('#led'+i),on=v.some(x=>x);el.style.opacity=on?1:0;el.style.background=`rgb(${v.join(',')})`;el.style.boxShadow=on?`0 0 25px 13px rgba(${v.join(',')},.5)`:'';});
 document.querySelectorAll('.pin').forEach((p,i)=>{p.classList.toggle('active',!!(pinModes[i]===1?outputPins[i]:inputPins[i]));p.setAttribute('aria-pressed',String(!!inputPins[i]));});
}
async function upload(buffer){
 if(!usb||suspended||uploading||m.sim_factory())return;
 let bytes=new Uint8Array(buffer);if(!bytes.length||bytes.length%512){log('Rejected: UF2 file must contain complete 512-byte blocks.');return;}
 uploading=true;cancel=false;log(`Receiving ${bytes.length/512} UF2 blocks…`);render();
 let accepted=false;
 for(let o=0;o<bytes.length;o+=512){
  if(cancel||!usb){log('Upload interrupted. Application stays stopped until a complete image is received.');break;}
  new Uint8Array(m.memory.buffer,m.sim_input(),512).set(bytes.subarray(o,o+512));let r=m.sim_write();
  if(r===2){clearApp();uploading=false;log('Disk command accepted · factory bootloader requested.');log('Runtime drive and serial disconnected; application flash preserved. Reset board to return.');render();return;}
  if(m.sim_paused())clearApp();
  if(r<0){log(`Firmware rejected (error ${r}). Resident region remains unchanged.`);break;}
  if(r===0)accepted=true;
  render();await new Promise(r=>setTimeout(r,45));
 }
 uploading=false;
 if(m.sim_state()===2&&accepted){log('All blocks verified; commit record written. Drive remains mounted.');recovery=false;runApp();}
 else if(accepted){m.ff_update_abort();recovery=true;log('No application commit. Ready for a fresh complete upload after reset.');}
 else log('No matching FireFLY Runtime firmware was written.');
 render();
}
async function fetchBytes(path){const r=await fetch(path);if(!r.ok)throw Error(`Cannot load ${path}: ${r.status}`);return r.arrayBuffer();}
$('#usb').addEventListener('change',e=>{
 usb=e.target.checked;m.sim_power(usb?1:0);suspended=false;$('#suspend').checked=false;
 if(!usb){if(uploading){cancel=true;clearApp();recovery=true;}led=[[0,0,0],[0,0,0]];log('USB removed · PHY off · 3 V battery operation.');}
 else{log('Supply detector wake · FIREFLY drive mounted.');forever=false;sleepUntil=now;}
 render();
});
$('#suspend').addEventListener('change',e=>{suspended=e.target.checked;if(suspended)led=[[0,0,0],[0,0,0]];else{forever=false;sleepUntil=now;}log(suspended?'Host suspended · application paused.':'Host resumed.');render();});
$('#battery').addEventListener('input',e=>{battery=+e.target.value;render();});
$('#touch').addEventListener('click',e=>{togglePin(5);e.currentTarget.setAttribute('aria-pressed',String(!!inputPins[5]));render();});
['PB3','PB0','PA6','PA3','PA2'].forEach((pin,i)=>{let b=document.createElement('button');b.className='pin';b.type='button';b.innerHTML=`D${i}<small>${pin}</small>`;b.setAttribute('aria-label',`D${i} ${pin} input level`);b.addEventListener('click',()=>{togglePin(i);render();});$('#pins').append(b);});
$('#upload').addEventListener('change',async e=>{if(e.target.files[0])await upload(await e.target.files[0].arrayBuffer());e.target.value='';});
$('#demo').addEventListener('click',async()=>upload(await fetchBytes('demo.uf2')));
$('#interrupt').addEventListener('click',()=>{cancel=true;m.ff_update_abort();clearApp();recovery=true;});
$('#reset').addEventListener('click',()=>{cancel=true;m.sim_reset();recovery=false;log('Board reset · commit checked.');runApp();render();});
$('#clear').addEventListener('click',()=>{$('#console').textContent='';});
$('#hang').addEventListener('click',()=>{
 if(!cpu){log('Load a sketch first to exercise an application hang.');return;}
 let code=flash.slice();new DataView(code.buffer).setUint32(cpu.header[4],0x0000006f,true);
 try{new RV32(code,api).loop();}catch(e){recover(e.message);}
});
$('#serial-form').addEventListener('submit',e=>{e.preventDefault();if(!usb||suspended||m.sim_factory()){log('Runtime serial unavailable without an active runtime USB connection.');return;}let s=$('#serial').value+'\n';serialIn.push(...encoder.encode(s));$('#serial').value='';log('Serial → '+s.trimEnd());forever=false;sleepUntil=now;});
const dz=$('#dropzone');for(let name of ['dragenter','dragover'])dz.addEventListener(name,e=>{e.preventDefault();dz.classList.add('drag');});dz.addEventListener('dragleave',()=>dz.classList.remove('drag'));dz.addEventListener('drop',async e=>{e.preventDefault();dz.classList.remove('drag');if(e.dataTransfer.files[0])await upload(await e.dataTransfer.files[0].arrayBuffer());});
$('#disk').addEventListener('click',()=>{let disk=new Uint8Array(8192*512);for(let i=0;i<8192;i++){m.sim_read(i);disk.set(new Uint8Array(m.memory.buffer,m.sim_output(),512),i*512);}const url=URL.createObjectURL(new Blob([disk]));let a=document.createElement('a');a.href=url;a.download='FIREFLY.img';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);log('Exported the actual synthesized FAT12 disk image.');});
$('#compile').addEventListener('click',async()=>{let b=$('#compile');b.disabled=true;$('#compile-note').textContent='Compiling the sketch…';try{let r=await fetch('/compile',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({source:$('#source').value})});if(!r.ok)throw Error((await r.text()).slice(0,1400));await upload(await r.arrayBuffer());$('#compile-note').textContent='Compiled and loaded.';}catch(e){log('Compiler: '+e.message);$('#compile-note').textContent='Run python3 firmware/tools/serve.py for local compilation.';}finally{b.disabled=false;}});
try{
 let wasm=await WebAssembly.instantiate(await fetchBytes('runtime.wasm'),{});m=wasm.instance.exports;m.sim_init();flash=new Uint8Array(m.memory.buffer,m.sim_flash(),63488);flash.set(new Uint8Array(await fetchBytes('resident.bin')));
 $('#source').value=await(await fetch('demo.ino')).text();log('Resident initialized · shared firmware update engine loaded.');log('No application installed. Load the demo or drop in a Runtime UF2.');
 function frame(t){let dt=Math.min(100,t-last);last=t;now+=dt;m.sim_tick(dt|0);
  if(cpu&&!uploading&&!recovery&&!(usb&&suspended)&&!forever&&now>=sleepUntil){try{cpu.loop();}catch(e){recover(e.message);}}
  render();requestAnimationFrame(frame);
 }requestAnimationFrame(frame);
 // Narrow read-only debug surface for reproducible simulator verification.
 window.fireflySim={model:m,get cpu(){return cpu;},get flash(){return flash;},get led(){return led;},upload,reset:()=>$('#reset').click()};
 render();
}catch(e){$('#status').textContent='Simulator failed to load';log(e.message);console.error(e);}
