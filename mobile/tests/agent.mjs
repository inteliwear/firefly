import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import '../shared/agent.js';

const source=await readFile(new URL('../../firmware/examples/ReferenceBlink/ReferenceBlink.ino',import.meta.url),'utf8');
const messages=[];const builds=[];
const result=await FireflyAgent.run({source,profile:'reference-3v3',prompt:'blink',sdk:'test-sdk',
  request:async value=>{ messages.push(structuredClone(value));return {choices:[{message:{content:JSON.stringify({source:messages.length===1?'invalid C++':source,summary:'Blink LED'})}}]}; },
  compile:async value=>{builds.push(value);return {ok:value===source,log:'error: invalid C++'};}
});
assert.equal(result.attempts,2);assert.equal(result.build.ok,true);
assert.match(messages[1][3].content,/error: invalid C\+\+/);
assert.equal(builds.length,2);
let calls=0;
const failed=await FireflyAgent.run({source,profile:'reference-3v3',prompt:'task',sdk:'sdk',
  request:async()=>{calls++;return {choices:[{message:{content:JSON.stringify({source:'bad',summary:'bad'})}}]};},
  compile:async()=>({ok:false,log:'failed'})});
assert.equal(calls,3);assert.equal(failed.build.ok,false);
await assert.rejects(FireflyAgent.run({source,profile:'firefly',prompt:'task',sdk:'sdk',request:async()=>({choices:[]}),compile:async()=>assert.fail('Must not compile invalid response')}),/Chat Completions/);
console.log('Agent: compiler feedback, repair, bounded attempts, and malformed response checked');
