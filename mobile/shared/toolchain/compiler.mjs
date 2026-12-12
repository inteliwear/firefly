import { WASI, File, OpenFile, ConsoleStdout, PreopenDirectory, Directory } from './wasi/index.js';

const BASE = 0x6000, LIMIT = 0xF700;
const encoder = new TextEncoder();
const word = (bytes, offset) => new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength).getUint32(offset,true);
const setWord = (bytes, offset, value) => new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength).setUint32(offset,value,true);
export function crc32(bytes) {
  let crc = 0xFFFFFFFF;
  for (const byte of bytes) {
    crc ^= byte;
    for (let bit=0;bit<8;bit++) crc=(crc>>>1)^((crc&1)?0xEDB88320:0);
  }
  return (~crc)>>>0;
}
export function seal(image) {
  if(image.length<64 || image.length>LIMIT-BASE || word(image,0)!==0x31504146 || word(image,4)!==1 || word(image,8)!==image.length)
    throw new Error('Compiler output is not a valid FireFLY SDK image');
  const inside = address => address>=BASE+64 && address<BASE+image.length && address%4===0;
  if(!inside(word(image,12)) || !inside(word(image,16))) throw new Error('Invalid application entry points');
  const ram = (start,size) => start>=0x20003000 && start<=0x20004800 && size<=0x20004800-start;
  for(const offset of [20,24,28,32,36,40,44])if(word(image,offset)%4)throw new Error('Unaligned application header');
  if(!ram(word(image,24),word(image,28)) || !ram(word(image,32),word(image,36))) throw new Error('Application RAM exceeds 6 KiB');
  if(word(image,20)<BASE || word(image,20)+word(image,28)>BASE+image.length) throw new Error('Invalid initialized data');
  const initStart=word(image,40), initEnd=word(image,44);
  if(initStart%4 || initEnd%4 || initStart<BASE || initEnd<initStart || initEnd>BASE+image.length) throw new Error('Invalid constructors');
  if(word(image,28)&&word(image,36)&&word(image,24)<word(image,32)+word(image,36)&&word(image,32)<word(image,24)+word(image,28))throw new Error('Overlapping application RAM');
  for(let p=initStart;p<initEnd;p+=4)if(!inside(word(image,p-BASE)))throw new Error('Invalid constructor entry');
  setWord(image,48,0);setWord(image,48,crc32(image));
  return image;
}
export function toUF2(image) {
  seal(image);
  const count=Math.ceil(image.length/256), tag=word(image,48), result=new Uint8Array(count*512);
  for(let i=0;i<count;i++) {
    const b=result.subarray(i*512,(i+1)*512);
    [0x0A324655,0x9E5D5157,0x2000,BASE+i*256,256,i,count,0x9CB1D728].forEach((v,j)=>setWord(b,j*4,v));
    b.fill(255,32,288);b.set(image.subarray(i*256,(i+1)*256),32);
    setWord(b,288,tag);setWord(b,508,0x0AB16F30);
  }
  return result;
}
export function factoryCommand() {
  const b=new Uint8Array(512);
  [0x0A324655,0x9E5D5157,0x2001,0,32,0,1,0x9CB1D728].forEach((v,j)=>setWord(b,j*4,v));
  b.set(encoder.encode('FireFLY factory ISP request v1\r\n'),32);setWord(b,508,0x0AB16F30);
  return b;
}
export function elfToImage(elf) {
  if(elf.length<52 || word(elf,0)!==0x464C457F || elf[4]!==1 || elf[5]!==1) throw new Error('Expected little-endian ELF32');
  const v=new DataView(elf.buffer,elf.byteOffset,elf.byteLength);
  if(v.getUint16(16,true)!==2 || v.getUint16(18,true)!==243 || (word(elf,36)&15)!==0) throw new Error('Expected an executable for RV32IM with soft-float ABI');
  const start=word(elf,28), stride=v.getUint16(42,true), count=v.getUint16(44,true);
  if(stride<32 || start+stride*count>elf.length) throw new Error('Invalid ELF program headers');
  const segments=[];let end=BASE;
  for(let i=0;i<count;i++) {
    const p=start+i*stride;
    if(word(elf,p)!==1 || !word(elf,p+16)) continue;
    const offset=word(elf,p+4), address=word(elf,p+12), size=word(elf,p+16);
    if(offset+size>elf.length || address<BASE || size>LIMIT-address || address>=LIMIT) throw new Error('ELF segment exceeds application flash');
    segments.push({offset,address,size});end=Math.max(end,address+size);
  }
  const image=new Uint8Array(end-BASE);image.fill(255);
  for(const {offset,address,size} of segments)image.set(elf.subarray(offset,offset+size),address-BASE);
  return seal(image);
}
export async function sha256(bytes) {
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
}
export function base64(bytes) {
  let value='';for(let i=0;i<bytes.length;i+=8192)value+=String.fromCharCode(...bytes.subarray(i,i+8192));
  return btoa(value);
}

export class LocalCompiler {
  constructor(module,bundle,builtins) { this.module=module;this.bundle=bundle;this.builtins=builtins; }
  async build(source,profile,progress=()=>{}) {
    if(typeof source!=='string' || !encoder.encode(source).length || encoder.encode(source).length>49152) throw new Error('Sketch must contain 1–49152 bytes');
    if(!['reference-3v3','firefly'].includes(profile)) throw new Error('Unknown board profile');
    const root=new Map();
    const put=(path,data) => {
      const parts=path.split('/').filter(Boolean);let dir=root;
      for(const p of parts.slice(0,-1)){if(!dir.has(p))dir.set(p,new Directory(new Map()));dir=dir.get(p).contents;}
      const file=new File(typeof data==='string'?encoder.encode(data):data);dir.set(parts.at(-1),file);return file;
    };
    for(const [path,text] of Object.entries(this.bundle.files))put(path,text);
    put('/project/Sketch.cpp',source);put('/lib/builtins.a',this.builtins);
    put('/build/.keep','');
    const log=[];let memory=0;
    const run=async(args,label) => {
      progress(label);
      let output='';
      const write=line=>{if(output.length<16000)output+=line+'\n';};
      const wasi=new WASI(args,['PWD=/','SOURCE_DATE_EPOCH=0'],[
        new OpenFile(new File([])),ConsoleStdout.lineBuffered(write),ConsoleStdout.lineBuffered(write),new PreopenDirectory('/',root)
      ],{debug:false});
      const instance=await WebAssembly.instantiate(this.module,{wasi_snapshot_preview1:wasi.wasiImport});
      let code;
      try { code=wasi.start(instance); }
      catch(error) { code=1; if(!output)output=error.message || String(error); }
      memory=Math.max(memory,instance.exports.memory.buffer.byteLength);
      log.push(label+(output?'\n'+output:''));
      return code===0;
    };
    const flags=['--target=riscv32-unknown-elf','-march=rv32im','-mabi=ilp32','-Os','-ffreestanding',
      '-fno-exceptions','-fno-rtti','-fno-threadsafe-statics','-fno-use-cxa-atexit','-fno-pic',
      '-ffunction-sections','-fdata-sections','-msmall-data-limit=0','-mno-relax',
      '-std=c++14','-Wall','-Wextra','-nostdinc','-isystem','/usr/include','-I/project'];
    for(const [name,label] of [['Sketch','Compiling sketch locally'],['entry','Compiling SDK entry points']]) {
      if(!await run(['clang',...flags,'-c',`/project/${name}.cpp`,'-o',`/build/${name}.o`],label)) return {ok:false,log:log.join('\n')};
    }
    if(!await run(['ld.lld','-m','elf32lriscv','--gc-sections','-T','/project/app.ld','/build/entry.o','/build/Sketch.o','/lib/builtins.a','-o','/build/Sketch.elf'],'Linking RISC-V application locally')) return {ok:false,log:log.join('\n')};
    const elf=root.get('build').contents.get('Sketch.elf')?.data;
    if(!elf?.length) return {ok:false,log:'Linker did not produce an executable'};
    const image=elfToImage(elf),uf2=toUF2(image);
    return {ok:true,profile,sourceSha256:await sha256(encoder.encode(source)),sha256:await sha256(uf2),
      bytes:uf2.length,applicationBytes:image.length,blocks:uf2.length/512,uf2:base64(uf2),
      compiler:'Clang 22.1.0 · WebAssembly · RV32IM',peakLinearMemory:memory,
      log:log.join('\n')+`\nBuilt on this device · ${image.length} / 38656 flash bytes`,elf,image};
  }
}
