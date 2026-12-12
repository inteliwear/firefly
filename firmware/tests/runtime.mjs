// SPDX-License-Identifier: MIT
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {RV32} from '../simulator/dist/cpu.js';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const dist=path.join(root,'simulator/dist');
const fixtureDir=path.join(root,'../.build/firefly-runtime/static-state');
const fixtureBuild=spawnSync(process.env.FIREFLY_PYTHON||'python3',[path.join(root,'tools/build.py'),'--app-only','--sketch',path.join(root,'tests/fixtures/StaticState.ino'),'--output',fixtureDir],{encoding:'utf8'});
assert.equal(fixtureBuild.status,0,fixtureBuild.stderr||fixtureBuild.error?.message);
const {instance}=await WebAssembly.instantiate(fs.readFileSync(path.join(dist,'runtime.wasm')),{});
const m=instance.exports, demo=new Uint8Array(fs.readFileSync(path.join(dist,'demo.uf2'))),resident=fs.readFileSync(path.join(dist,'resident.bin'));
let flash=new Uint8Array(m.memory.buffer,m.sim_flash(),63488),checks=0;
function reset(){m.sim_init();flash.set(resident);}
function write(block){new Uint8Array(m.memory.buffer,m.sim_input(),512).set(block);return m.sim_write();}
function blocks(data){return Array.from({length:data.length/512},(_,i)=>data.slice(i*512,(i+1)*512));}
function word(b,off,v){new DataView(b.buffer,b.byteOffset,b.byteLength).setUint32(off,v,true);}
function crc(bytes){let c=0xffffffff;for(let b of bytes){c^=b;for(let i=0;i<8;i++)c=(c>>>1)^(0xedb88320&-(c&1));}return(~c)>>>0;}
function makeImage(size=38656){
 const a=new Uint8Array(size).fill(0x13);[0x31504146,1,size,0x6040,0x6044,0x6000+size,0x20003000,0,0x20003000,0,0x6040,0x6040,0,0,0,0].forEach((x,i)=>word(a,i*4,x));return a;
}
function makeUF2(a){
 word(a,48,0);word(a,48,crc(a));const tag=new DataView(a.buffer).getUint32(48,true);let n=Math.ceil(a.length/256),data=new Uint8Array(n*512);
 for(let i=0;i<n;i++){let b=data.subarray(i*512,(i+1)*512);[0x0a324655,0x9e5d5157,0x2000,0x6000+256*i,256,i,n,0x9cb1d728].forEach((v,j)=>word(b,j*4,v));b.fill(255,32,288);b.set(a.subarray(256*i,256*(i+1)),32);word(b,288,tag);word(b,508,0x0ab16f30);}return data;
}
function test(name,f){reset();f();checks++;console.log('PASS',name);}
test('Empty board stays in recovery',()=>assert.equal(m.sim_valid(),0));
test('Out-of-order upload and duplicates commit exact application',()=>{
 const b=blocks(demo).reverse();for(const x of b){assert.equal(write(x),0);assert.equal(write(x),0);}assert.equal(m.sim_valid(),1);assert.equal(m.sim_state(),2);
 assert.deepEqual(Buffer.from(flash.slice(0,resident.length)),resident);
});
test('Completed duplicate writes leave committed image intact',()=>{for(const b of blocks(demo))write(b);const before=flash.slice();for(const b of blocks(demo).reverse())assert.equal(write(b),0);assert.deepEqual(flash,before);});
test('FAT housekeeping writes are ignored',()=>{assert.equal(write(new Uint8Array(512)),1);assert.equal(m.sim_paused(),0);});
const factoryCommand=new Uint8Array(fs.readFileSync(path.join(dist,'FACTORY.UF2')));
test('Disk factory command waits for a successful write completion and preserves all flash',()=>{
 for(const b of blocks(demo))write(b);const before=flash.slice();m.sim_disk_begin();
 new Uint8Array(m.memory.buffer,m.sim_input(),512).set(factoryCommand);
 assert.equal(m.sim_disk_data(),2);assert.equal(m.sim_factory(),0);
 m.sim_disk_complete(1);assert.equal(m.sim_factory(),1);
 assert.deepEqual(flash,before);assert.equal(m.sim_valid(),1);
 m.sim_reset();assert.equal(m.sim_factory(),0);assert.equal(m.sim_valid(),1);
});
test('Failed, aborted and unplugged disk commands do not enter factory mode',()=>{
 for(const operation of ['failed','reset','unplug']) {
  m.sim_disk_begin();new Uint8Array(m.memory.buffer,m.sim_input(),512).set(factoryCommand);
  assert.equal(m.sim_disk_data(),2);
  if(operation==='reset')m.sim_disk_begin();
  if(operation==='unplug')m.sim_power(0);
  m.sim_disk_complete(operation==='failed'?0:1);
  assert.equal(m.sim_factory(),0);m.sim_power(1);
 }
 assert.equal(m.sim_paused(),0);
});
test('Every single-byte mutation of the factory command is rejected as a recovery request',()=>{
 for(let i=0;i<512;i++){const bad=factoryCommand.slice();bad[i]^=1;write(bad);assert.equal(m.sim_factory(),0,`mutated byte ${i}`);}
 assert.equal(m.sim_paused(),0);assert.equal(m.sim_valid(),0);
});
test('Disk factory command works in empty recovery and refuses battery-only operation',()=>{
 m.sim_power(0);assert.equal(write(factoryCommand),-6);assert.equal(m.sim_factory(),0);
 m.sim_power(1);assert.equal(write(factoryCommand),2);assert.equal(m.sim_factory(),1);assert.equal(m.sim_valid(),0);
});
test('Wrong-family UF2 never pauses or erases the application',()=>{for(const b of blocks(demo))write(b);const b=demo.slice(0,512);word(b,28,0xE48BFF56);const before=flash.slice();assert.equal(write(b),1);assert.equal(m.sim_valid(),1);assert.deepEqual(flash,before);});
test('Resident address and metadata address rejected before erase',()=>{for(const addr of [0,0x400,0x5f00,0xf700,0xffffff00]){const b=demo.slice(0,512);word(b,12,addr);assert.equal(write(b),-2);}assert.equal(m.sim_paused(),0);});
test('Illegal payload sizes and flags are rejected',()=>{let b=demo.slice(0,512);word(b,16,476);assert.equal(write(b),-1);b=demo.slice(0,512);word(b,8,0x2001);assert.equal(write(b),-1);});
test('Corrupt payload never gains a commit record',()=>{let bs=blocks(demo);bs.at(-1)[80]^=1;for(const b of bs)write(b);assert.equal(m.sim_valid(),0);assert.equal(m.sim_state(),3);});
test('Conflicting duplicate page aborts the update',()=>{const b=demo.slice(0,512);assert.equal(write(b),0);b[110]^=1;assert.equal(write(b),-7);assert.equal(m.sim_valid(),0);});
test('Missing blocks time out without booting a partial image',()=>{write(demo.slice(0,512));m.sim_tick(15001);assert.equal(m.sim_state(),3);assert.equal(m.sim_valid(),0);});
test('Unplug mid-update remains recoverable after reconnect',()=>{write(demo.slice(0,512));m.sim_power(0);m.sim_reset();assert.equal(m.sim_valid(),0);assert.equal(write(demo.slice(512,1024)),-6);m.sim_power(1);for(const b of blocks(demo))assert.equal(write(b),0);assert.equal(m.sim_valid(),1);});
test('Flash programming failure never commits',()=>{m.sim_flash_fail();assert.equal(write(demo.slice(0,512)),-4);assert.equal(m.sim_valid(),0);});
test('Commit CRC catches later flash corruption',()=>{for(const b of blocks(demo))write(b);assert.equal(m.sim_valid(),1);flash[0x6080]^=1;assert.equal(m.sim_valid(),0);});
test('Board reset preserves committed application',()=>{for(const b of blocks(demo))write(b);m.sim_reset();assert.equal(m.sim_valid(),1);});
test('Maximum 151-page application fits and protects the resident',()=>{let big=makeUF2(makeImage());for(const b of blocks(big).reverse())assert.equal(write(b),0);assert.equal(m.sim_valid(),1);assert.equal(m.sim_received(),151);assert.deepEqual(Buffer.from(flash.slice(0,resident.length)),resident);});
test('Repeated uploads work without resetting or unmounting the drive',()=>{for(const b of blocks(demo))write(b);let big=makeUF2(makeImage());for(const b of blocks(big).reverse())assert.equal(write(b),0);assert.equal(m.sim_valid(),1);for(const b of blocks(demo).reverse())assert.equal(write(b),0);assert.equal(m.sim_valid(),1);});
test('Retry of the same image recovers from a failed transfer',()=>{let bs=blocks(demo),bad=bs[0].slice();bad[90]^=1;write(bs[0]);write(bad);assert.equal(m.sim_valid(),0);for(const b of bs)assert.equal(write(b),0);assert.equal(m.sim_valid(),1);});
test('Valid-checksum image with resident RAM destination is rejected',()=>{let image=makeImage(256);word(image,24,0x20000000);word(image,28,4);word(image,20,0x6040);for(const b of blocks(makeUF2(image)))write(b);assert.equal(m.sim_valid(),0);assert.equal(m.sim_error()|0,-5);});
test('Synthesized disk has coherent FAT12 geometry and identity files',()=>{
 function sector(lba){m.sim_read(lba);return new Uint8Array(m.memory.buffer,m.sim_output(),512).slice();}
 let b=sector(0),v=new DataView(b.buffer);assert.equal(v.getUint16(11,true),512);assert.equal(v.getUint16(19,true),8192);assert.equal(b[13],4);assert.equal(v.getUint16(22,true),7);assert.equal(v.getUint16(510,true),0xaa55);
 assert.deepEqual(sector(1),sector(8));assert.match(new TextDecoder().decode(sector(15)),/INFO_UF2TXT/);assert.match(new TextDecoder().decode(sector(17)),/CH32X035F8U6/);
 let disk=new Uint8Array(4194304);for(let i=0;i<8192;i++)disk.set(sector(i),i*512);fs.mkdirSync(path.join(root,'../.build/firefly-runtime'),{recursive:true});fs.writeFileSync(path.join(root,'../.build/firefly-runtime/FIREFLY.img'),disk);
});
test('Application reboot waits for successful WRITE10 acknowledgement and host quiet',()=>{
 for(const b of blocks(demo)){new Uint8Array(m.memory.buffer,m.sim_input(),512).set(b);m.sim_disk_begin();assert.equal(m.sim_disk_data(),0);}
 assert.equal(m.sim_valid(),1);m.sim_tick(1000);assert.equal(m.sim_reboot_due(),0);
 m.sim_disk_complete(0);m.sim_tick(1000);assert.equal(m.sim_reboot_due(),0);
 m.sim_disk_complete(1);m.sim_tick(749);assert.equal(m.sim_reboot_due(),0);m.sim_tick(1);assert.equal(m.sim_reboot_due(),1);
 m.sim_reset();assert.equal(m.sim_reboot_due(),0);assert.equal(m.sim_valid(),1);
});
test('Trailing filesystem writes defer app reboot; incomplete and factory writes never arm it',()=>{
 write(blocks(demo)[0]);assert.equal(m.sim_reboot_due(),0);
 for(const b of blocks(demo))write(b);
 m.sim_tick(500);write(new Uint8Array(512));m.sim_tick(500);assert.equal(m.sim_reboot_due(),0);
 m.sim_tick(250);assert.equal(m.sim_reboot_due(),1);
 m.sim_reset();assert.equal(write(factoryCommand),2);m.sim_tick(1000);assert.equal(m.sim_reboot_due(),0);
});
test('Actual RISC-V sketch calls runtime ABI for LEDs, USB and sleep',()=>{
 for(const b of blocks(demo))write(b);
 let colors=[],sleep=0,connected=1,touch=0,text='',now=0;
 const cpu=new RV32(flash,(i,a,c)=>{switch(i){case 0:return now;case 3:return touch;case 4:colors[a[0]]=a.slice(1);break;case 5:sleep=a[0]>>>0;break;case 6:return connected;case 7:return -1;case 8:text+=new TextDecoder().decode(c.bytes(a[0],a[1]));return a[1];}return 0;});
 cpu.setup();assert.match(text,/resident runtime ready/);cpu.loop();assert.equal(sleep,20);assert.equal(colors.length,2);assert.notDeepEqual(colors[0],[0,0,0]);
 now=800;touch=1;cpu.loop();assert.equal(colors[0][0],100);
 connected=0;cpu.loop();assert.equal(sleep,0xffffffff);assert.deepEqual(colors,[[0,0,0],[0,0,0]]);assert.ok(cpu.instructions>50);
});
test('Interpreter traps runaway code and writes into resident RAM',()=>{
 for(const b of blocks(demo))write(b);let copy=flash.slice(),v=new DataView(copy.buffer);let loop=v.getUint32(0x6010,true);v.setUint32(loop,0x0000006f,true);
 let c=new RV32(copy,()=>0);assert.throws(()=>c.loop(),/instruction budget/);assert.throws(()=>c.store(0x20000000,4,1),/resident/);
});
test('Compiled C++ static data and constructors work across the ABI',()=>{
 for(const b of blocks(new Uint8Array(fs.readFileSync(path.join(fixtureDir,'StaticState.uf2')))))write(b);
 assert.equal(m.sim_valid(),1);let output=0,color=[];let c=new RV32(flash,(i,a)=>{if(i===2&&a[0]===0)output=a[1];if(i===4)color=a.slice(1);return 0;});c.setup();c.loop();assert.equal(output,1);assert.deepEqual(color,[3,4,5]);
});
test('Reference PB12 sketch blinks once per second without blocking USB service',()=>{
 const buildDir=path.join(root,'../.build/firefly-runtime/reference-blink-test');
 const b=spawnSync(process.env.FIREFLY_PYTHON||'python3',[path.join(root,'tools/build.py'),'--app-only','--sketch',path.join(root,'examples/ReferenceBlink/ReferenceBlink.ino'),'--output',buildDir],{encoding:'utf8'});
 assert.equal(b.status,0,b.stderr||b.error?.message);
 for(const block of blocks(new Uint8Array(fs.readFileSync(path.join(buildDir,'ReferenceBlink.uf2')))))assert.equal(write(block),0);
 let now=0,levels=[],modes=[],sleep=0;
 const c=new RV32(flash,(i,a)=>{
   if(i===0)return now;
   if(i===1)modes.push(a.slice(0,2));
   if(i===2)levels.push(a.slice(0,2));
   if(i===5)sleep=a[0];
   if(i===7)return -1;
   return 0;
 });
 c.setup();for(now of [0,499,500,999,1000])c.loop();
 assert.deepEqual(modes,[[8,1]]);assert.deepEqual(levels,[[8,0],[8,1],[8,0]]);assert.equal(sleep,1);
});
console.log(`${checks} functional checks passed`);
