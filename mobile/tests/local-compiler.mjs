import assert from 'node:assert/strict';
import fs from 'node:fs';
import { LocalCompiler, factoryCommand, elfToImage, toUF2, crc32 } from '../shared/toolchain/compiler.mjs';
import { RV32 } from '../../firmware/simulator/dist/cpu.js';

const root=new URL('../../',import.meta.url), dir=new URL('../shared/toolchain/',import.meta.url);
const read=name=>fs.readFileSync(new URL(name,root));
const c=new LocalCompiler(await WebAssembly.compile(fs.readFileSync(new URL('clang.wasm',dir))),
  JSON.parse(fs.readFileSync(new URL('sdk.json',dir))),fs.readFileSync(new URL('builtins.a',dir)));
const {instance}=await WebAssembly.instantiate(read('firmware/simulator/dist/runtime.wasm'),{});
const m=instance.exports, resident=read('firmware/simulator/dist/resident.bin');
let checks=0;
function loaded(result) {
  assert.equal(result.ok,true,result.log);
  m.sim_init();const flash=new Uint8Array(m.memory.buffer,m.sim_flash(),63488);flash.set(resident);
  const uf2=Buffer.from(result.uf2,'base64');
  for(let i=0;i<uf2.length;i+=512) {
    new Uint8Array(m.memory.buffer,m.sim_input(),512).set(uf2.subarray(i,i+512));
    assert.equal(m.sim_write(),0);
  }
  assert.equal(m.sim_valid(),1,'Resident loader must accept compiler output');
  return flash;
}
async function test(name,fn) { await fn();checks++;console.log('PASS',name); }
let blink;
await test('Real Wasm Clang output is accepted by resident and blinks PB12 at 500 ms',async()=>{
  blink=await c.build(read('firmware/examples/ReferenceBlink/ReferenceBlink.ino').toString(),'reference-3v3');
  const flash=loaded(blink);let now=0,levels=[],sleep;
  const cpu=new RV32(flash,(i,a)=>{if(i===0)return now;if(i===2)levels.push(a.slice(0,2));if(i===5)sleep=a[0];if(i===7)return -1;return 0;});
  cpu.setup();for(now of [0,499,500,999,1000])cpu.loop();
  assert.deepEqual(levels,[[8,0],[8,1],[8,0]]);assert.equal(sleep,1);
});
await test('Wasm compiler handles initialized data and C++ constructors',async()=>{
  const built=await c.build(read('firmware/tests/fixtures/StaticState.ino').toString(),'firefly');
  const flash=loaded(built);let output=0,color=[];
  const cpu=new RV32(flash,(i,a)=>{if(i===2&&a[0]===0)output=a[1];if(i===4)color=a.slice(1);return 0;});
  cpu.setup();cpu.loop();assert.equal(output,1);assert.deepEqual(color,[3,4,5]);
});
await test('Bundled compiler runtime supports soft float and 64-bit division on RV32IM',async()=>{
  const source=`#include <Arduino.h>\nvolatile double input=3.5;volatile uint64_t count=0x123456789abcdefULL;\nvoid setup(){}\nvoid loop(){digitalWrite(0,(uint32_t)(input*2.0)==7);Serial.write((uint8_t)(count/7));FireFLY.sleepFor(1);}`;
  const flash=loaded(await c.build(source,'firefly'));let output=0,value=-1;
  const cpu=new RV32(flash,(i,a,core)=>{if(i===2)output=a[1];if(i===8)value=core.bytes(a[0],a[1])[0];return i===8?a[1]:0;});
  cpu.setup();cpu.loop();assert.equal(output,1);assert.equal(value,Number((0x123456789abcdefn/7n)&255n));
});
await test('Bad source and missing headers yield diagnostics and no UF2',async()=>{
  for(const source of ['invalid C++','#include <does-not-exist.h>\nvoid setup(){}void loop(){}']) {
    const result=await c.build(source,'reference-3v3');assert.equal(result.ok,false);assert.match(result.log,/error:/);assert.equal(result.uf2,undefined);
  }
});
await test('Oversized application flash and RAM fail linking',async()=>{
  for(const source of ['#include <Arduino.h>\nconst uint8_t huge[40000]={1};void setup(){Serial.write(huge,sizeof(huge));}void loop(){}',
    '#include <Arduino.h>\nvolatile uint8_t huge[8192];void setup(){huge[0]=1;}void loop(){}']) {
    const result=await c.build(source,'firefly');assert.equal(result.ok,false);assert.equal(result.uf2,undefined);
  }
});
await test('A good build after a failed build is deterministic',async()=>{
  const result=await c.build(read('firmware/examples/ReferenceBlink/ReferenceBlink.ino').toString(),'reference-3v3');
  assert.equal(result.sha256,blink.sha256);assert.equal(result.uf2,blink.uf2);
});
await test('Invalid profiles, excessive source, and malformed ELF are rejected',async()=>{
  await assert.rejects(c.build('x','other'),/profile/);
  await assert.rejects(c.build('x'.repeat(50000),'firefly'),/49152/);
  assert.throws(()=>elfToImage(new Uint8Array(52)),/ELF32/);
  const bad=blink.elf.slice();bad[36]|=1;assert.throws(()=>elfToImage(bad),/RV32IM/);
});
const out=new URL('../../.build/mobile/tests/',import.meta.url);fs.mkdirSync(out,{recursive:true});
fs.writeFileSync(new URL('Sketch.uf2',out),Buffer.from(blink.uf2,'base64'));
fs.writeFileSync(new URL('FACTORY.UF2',out),factoryCommand());
fs.writeFileSync(new URL('local-build.json',out),JSON.stringify({sha256:blink.sha256,applicationBytes:blink.applicationBytes,peakLinearMemory:blink.peakLinearMemory,checks},null,2)+'\n');
console.log(`${checks} local compiler integration checks passed`);
