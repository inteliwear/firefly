import assert from 'node:assert/strict';
import fs from 'node:fs';
import {RV32} from '../../firmware/simulator/dist/cpu.js';
const {instance:{exports:m}}=await WebAssembly.instantiate(fs.readFileSync('firmware/simulator/dist/runtime.wasm'),{});
function load(name) {
 m.sim_init();const flash=new Uint8Array(m.memory.buffer,m.sim_flash(),63488);
 flash.set(fs.readFileSync('.build/firefly-runtime/pg4-fireflies/resident.bin'));
 const uf2=fs.readFileSync('.build/arduino-uf2/'+name+'/'+name+'.ino.uf2');
 for(let offset=0;offset<uf2.length;offset+=512){new Uint8Array(m.memory.buffer,m.sim_input(),512).set(uf2.subarray(offset,offset+512));assert.equal(m.sim_write(),0);}
 assert.equal(m.sim_valid(),1);return flash;
}
const input=Array.from({length:128},(_,i)=>i),output=[];
let sleep=0;
const serial=new RV32(load('USBSerial'),(i,a,c)=>{
 if(i===7)return input.length?input.shift():-1;
 if(i===8){output.push(...c.bytes(a[0],a[1]));return a[1];}
 if(i===5)sleep=a[0];return 0;
});
serial.setup();serial.loop();serial.loop();serial.loop();
assert.deepEqual(output,Array.from({length:128},(_,i)=>i));assert.equal(sleep,1);
let now=0;const colors=[];
const pixel=new RV32(load('PixelBlink'),(i,a)=>{if(i===0)return now;if(i===4)colors.push(a);return 0;});
pixel.setup();pixel.loop();assert.equal(colors.length,0);now=500;pixel.loop();assert.deepEqual(colors,[[0,8,0,0],[1,0,8,0]]);now=1000;pixel.loop();assert.deepEqual(colors.slice(-2),[[0,0,0,0],[1,0,0,0]]);
console.log('Real Arduino IDE binaries: resident UF2 validator accepts both; RV32 execution verifies 128-byte serial echo and 500ms LED timing');

// Exercise the compiled firefly animation, including the millis() wrap boundary.
function checkFireflies(start, usb) {
 now=start;const levels=[0,0],samples=[[],[]],sleeps=[];
 const animation=new RV32(load('Fireflies'),(i,a)=>{
  if(i===0)return now>>>0;
  if(i===4){assert.ok(a[0]<2);assert.equal(a[3],0);assert.equal(a[1],a[2]>>>1);assert.ok(a[2]<=40);levels[a[0]]=a[2];}
  if(i===5)sleeps.push(a[0]);
  if(i===6)return usb?1:0;
  return 0;
 });
 animation.setup();
 for(let elapsed=0;elapsed<20000;elapsed+=10){now=(start+elapsed)>>>0;animation.loop();for(let i=0;i<2;i++)samples[i].push(levels[i]);}
 for(const values of samples){assert.ok(values.some(v=>v>0));assert.ok(values.filter(v=>v===0).length>500);assert.ok(new Set(values).size>3);if(!usb)assert.ok(Math.max(...values)<=10);for(let i=1;i<values.length;i++)assert.ok(Math.abs(values[i]-values[i-1])<=2,'Fade must have no abrupt brightness jumps');}
 assert.ok(samples[0].some((v,i)=>v>0&&samples[1][i]===0));
 assert.ok(samples[1].some((v,i)=>v>0&&samples[0][i]===0));
 assert.ok(sleeps.every(ms=>ms===10));
}
checkFireflies(0,true);checkFireflies(0xffffff00,true);checkFireflies(0,false);
console.log('Fireflies: independent glows, dark pauses, fades, battery dimming and timer wrap pass in the compiled RV32 sketch');
