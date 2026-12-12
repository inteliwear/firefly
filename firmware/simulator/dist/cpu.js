// SPDX-License-Identifier: MIT
// Functional RV32IM interpreter. Runs the exact SDK-produced application binary.
// Peripheral services are intercepted at the real resident ABI table addresses.
export class RV32 {
 constructor(flash,api){this.flash=flash;this.ram=new Uint8Array(20480);this.r=new Int32Array(32);this.api=api;this.calls=new Map();this.instructions=0;
  const apiSize=this.load(0x408,4)>>>0;
  if(this.load(0x400,4)!==0x31494241||this.load(0x404,4)!==1||apiSize<52||apiSize>128)throw Error('Unsupported resident ABI table');
  for(let i=0;i<(apiSize-12)/4;i++)this.calls.set(this.load(0x40c+i*4,4)>>>0,i);
  this.header=Array.from({length:16},(_,i)=>this.load(0x6000+i*4,4)>>>0);
  const h=this.header;
  this.ram.set(this.flash.slice(h[5],h[5]+h[7]),h[6]-0x20000000);
 }
 location(a,n,write=false){a>>>=0;if(a>=0x20000000&&a+n<=0x20005000){if(write&&(a<0x20002000||a+n>0x20004800))throw Error('Application wrote resident/reserved RAM');return[this.ram,a-0x20000000];}
  if(!write&&a+n<=this.flash.length)return[this.flash,a];throw Error(`Unsupported memory ${write?'write':'read'} at 0x${a.toString(16)}`);
 }
 load(a,n,signed=false){let[m,o]=this.location(a,n);let v=0;for(let i=0;i<n;i++)v|=m[o+i]<<(i*8);return signed?n===1?(v<<24)>>24:n===2?(v<<16)>>16:v:v;}
 store(a,n,v){let[m,o]=this.location(a,n,true);for(let i=0;i<n;i++)m[o+i]=(v>>>(8*i))&255;}
 bytes(a,n){let[m,o]=this.location(a,n);return m.slice(o,o+n);}
 invoke(entry,budget=200000){
  this.r[1]=-4;this.r[2]=0x20003000;this.pc=entry>>>0;
  while(this.pc!==0xfffffffc){
   if(--budget<0)throw Error('Application did not return within the simulator instruction budget; recovery entered');
   let apiIndex=this.calls.get(this.pc);
   if(apiIndex!==undefined){this.r[10]=this.api(apiIndex,[...this.r.slice(10,14)],this)|0;this.pc=this.r[1]>>>0;this.r[0]=0;continue;}
   this.step();this.instructions++;
  }
 }
 setup(){for(let p=this.header[10];p<this.header[11];p+=4)this.invoke(this.load(p,4)>>>0);this.invoke(this.header[3]);}
 loop(){this.invoke(this.header[4]);}
 step(){
  let pc=this.pc,ins=this.load(pc,4)>>>0,op=ins&127,rd=(ins>>>7)&31,f=(ins>>>12)&7,rs1=(ins>>>15)&31,rs2=(ins>>>20)&31,top=ins>>>25;
  let a=this.r[rs1],b=this.r[rs2],imm=ins>>20,v=0,write=true,next=(pc+4)>>>0;
  switch(op){
   case 0x37:v=ins&0xfffff000;break;
   case 0x17:v=pc+(ins&0xfffff000);break;
   case 0x6f:{let j=((ins>>>31)<<20)|(((ins>>>12)&255)<<12)|(((ins>>>20)&1)<<11)|(((ins>>>21)&1023)<<1);j=(j<<11)>>11;v=pc+4;next=(pc+j)>>>0;break;}
   case 0x67:if(f)throw Error('Invalid JALR');v=pc+4;next=((a+imm)&~1)>>>0;break;
   case 0x63:{let off=((ins>>>31)<<12)|(((ins>>>7)&1)<<11)|(((ins>>>25)&63)<<5)|(((ins>>>8)&15)<<1);off=(off<<19)>>19;
    let take=f===0?a===b:f===1?a!==b:f===4?a<b:f===5?a>=b:f===6?(a>>>0)<(b>>>0):f===7?(a>>>0)>=(b>>>0):null;if(take===null)throw Error('Invalid branch');if(take)next=(pc+off)>>>0;write=false;break;}
   case 0x03:{let addr=(a+imm)>>>0;if(f===0)v=this.load(addr,1,true);else if(f===1)v=this.load(addr,2,true);else if(f===2)v=this.load(addr,4);else if(f===4)v=this.load(addr,1);else if(f===5)v=this.load(addr,2);else throw Error('Invalid load');break;}
   case 0x23:{let off=(((ins>>>25)<<5)|((ins>>>7)&31));off=(off<<20)>>20;if(f>2)throw Error('Invalid store');this.store((a+off)>>>0,1<<f,b);write=false;break;}
   case 0x13:
    if(f===0)v=a+imm;else if(f===2)v=a<imm?1:0;else if(f===3)v=(a>>>0)<(imm>>>0)?1:0;else if(f===4)v=a^imm;else if(f===6)v=a|imm;else if(f===7)v=a&imm;else if(f===1)v=a<<(imm&31);else if(f===5)v=top===32?a>>(imm&31):a>>>(imm&31);break;
   case 0x33:
    if(top===1){
     if(f===0)v=Math.imul(a,b);
     else if(f<=3){let aa=f===3?BigInt(a>>>0):BigInt(a),bb=f===1?BigInt(b):BigInt(b>>>0);v=Number(BigInt.asIntN(32,(aa*bb)>>32n));}
     else if(f===4)v=b===0?-1:Math.trunc(a/b);else if(f===5)v=b===0?-1:Math.trunc((a>>>0)/(b>>>0));
     else if(f===6)v=b===0?a:a%b;else v=b===0?a:(a>>>0)%(b>>>0);
    }else if(f===0)v=top===32?a-b:a+b;else if(f===1)v=a<<(b&31);else if(f===2)v=a<b?1:0;else if(f===3)v=(a>>>0)<(b>>>0)?1:0;else if(f===4)v=a^b;else if(f===5)v=top===32?a>>(b&31):a>>>(b&31);else if(f===6)v=a|b;else v=a&b;
    break;
   case 0x0f:write=false;break;
   default:throw Error(`Unsupported instruction 0x${ins.toString(16)} at 0x${pc.toString(16)}; use Runtime SDK RV32IM applications`);
  }
  if(write&&rd)this.r[rd]=v|0;this.r[0]=0;this.pc=next;
 }
}
