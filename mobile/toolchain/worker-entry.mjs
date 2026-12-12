import { LocalCompiler, sha256 } from '../shared/toolchain/compiler.mjs';
let compiler;
async function load() {
  const manifest=await (await fetch('toolchain/manifest.json')).json();
  const read=async(name) => {
    const response=await fetch('toolchain/'+name);
    if(!response.ok)throw new Error('Bundled compiler asset missing: '+name);
    const data=new Uint8Array(await response.arrayBuffer());
    if(await sha256(data)!==manifest.assets[name].sha256)throw new Error('Bundled compiler integrity check failed: '+name);
    return data;
  };
  postMessage({progress:'Loading the bundled Wasm compiler'});
  const [wasm,bundle,builtins]=await Promise.all([read('clang.wasm'),read('sdk.json'),read('builtins.a')]);
  compiler=new LocalCompiler(await WebAssembly.compile(wasm),JSON.parse(new TextDecoder().decode(bundle)),builtins);
}
self.onmessage=async({data}) => {
  const {id,source,profile}=data;
  try {
    if(!compiler)await load();
    const result=await compiler.build(source,profile,message=>postMessage({id,progress:message}));
    // Native upload and export need UF2 only; keep ELF bytes inside the worker.
    delete result.elf;delete result.image;
    postMessage({id,result});
  } catch(error) { postMessage({id,error:error.message || String(error)}); }
};
