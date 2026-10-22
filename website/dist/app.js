'use strict';
const pads=[
 {
  "name": "D0",
  "port": "PB3 · MCU pin 12",
  "x": 410,
  "y": 334,
  "side": "right",
  "category": "DIGITAL I/O",
  "description": "A digital input or output near the bottom corner.",
  "code": "D0 → PB3",
  "note": "A button can connect D0 to GND."
 },
 {
  "name": "D1",
  "port": "PB0 · MCU pin 10",
  "x": 410,
  "y": 258,
  "side": "right",
  "category": "DIGITAL + ANALOG",
  "description": "A digital I/O with an analog input function.",
  "code": "D1 → PB0",
  "note": "Use the PG.4 physical pin map when adapting firmware."
 },
 {
  "name": "D2",
  "port": "PA5 · MCU pin 7",
  "x": 410,
  "y": 182,
  "side": "right",
  "category": "DIGITAL + ANALOG",
  "description": "PG.4 moves this contact to PA5. PA6 now detects USB power.",
  "code": "D2 → PA5",
  "note": "The earlier Arduino package maps D2 differently; do not use it unchanged."
 },
 {
  "name": "D3",
  "port": "PA3 · MCU pin 5",
  "x": 410,
  "y": 106,
  "side": "right",
  "category": "DIGITAL I/O",
  "description": "A digital input or output near the upper corner.",
  "code": "D3 → PA3",
  "note": "PA3 analog behavior depends on silicon revision."
 },
 {
  "name": "D4",
  "port": "PA1 · MCU pin 3",
  "x": 334,
  "y": 30,
  "side": "top",
  "category": "DIGITAL I/O",
  "description": "The fifth GPIO, next to VCC. PG.4 uses PA1 here.",
  "code": "D4 → PA1",
  "note": "PA2 now controls the battery MOSFET; the earlier firmware mapping must be updated."
 },
 {
  "name": "VCC",
  "port": "VSYS · supply rail",
  "x": 258,
  "y": 30,
  "side": "top",
  "category": "POWER RAIL",
  "description": "USB feeds a 3.3 V LDO and MOSFET. Battery power bypasses the LDO and follows the cell when its MOSFET is enabled.",
  "code": "USB → 3.3 V LDO → MOSFET → VCC\nBAT → MOSFET → VCC",
  "note": "The GPIO-controlled power paths require PG.4 firmware and bench validation."
 },
 {
  "name": "BAT",
  "port": "BAT+ · battery positive",
  "x": 258,
  "y": 410,
  "side": "bottom",
  "category": "BATTERY INPUT",
  "description": "Connect battery positive here and battery negative to GND.",
  "code": "Battery + → BAT\nBattery − → GND",
  "note": "No charger, reverse-polarity protection or low-voltage cutoff. LED operation is not guaranteed across a CR2032’s discharge range."
 },
 {
  "name": "GND",
  "port": "Common ground",
  "x": 334,
  "y": 410,
  "side": "bottom",
  "category": "GROUND",
  "description": "The shared reference for signals, peripherals and battery negative.",
  "code": "Sensor GND → GND\nBattery − → GND",
  "note": "Use a common ground when connecting another circuit."
 }
];
const ns='http://www.w3.org/2000/svg';const container=document.querySelector('#pad-buttons');
pads.forEach((pad,i)=>{
 const g=document.createElementNS(ns,'g');g.classList.add('pad');g.setAttribute('role','button');g.setAttribute('tabindex','0');g.setAttribute('aria-label',`${pad.name}, ${pad.port}`);g.dataset.index=i;
 const hit=document.createElementNS(ns,'rect');hit.setAttribute('x',pad.x-24);hit.setAttribute('y',pad.y-24);hit.setAttribute('width',48);hit.setAttribute('height',48);hit.setAttribute('class','hit-target');g.append(hit);
 for(const [r,cls] of [[26.6,'pad-ring'],[11.4,'pad-hole']]){const c=document.createElementNS(ns,'circle');c.setAttribute('cx',pad.x);c.setAttribute('cy',pad.y);c.setAttribute('r',r);c.setAttribute('class',cls);c.setAttribute('clip-path','url(#body-clip)');g.append(c);}
 const text=document.createElementNS(ns,'text');text.setAttribute('x',pad.side==='right'?pad.x-36:pad.x);text.setAttribute('y',pad.side==='top'?pad.y+46:pad.side==='bottom'?pad.y-37:pad.y+5);text.setAttribute('text-anchor',pad.side==='right'?'end':'middle');text.textContent=pad.name;g.append(text);
 g.addEventListener('click',()=>selectPad(i));g.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();selectPad(i)}});container.append(g);
});
function selectPad(index){const p=pads[index];document.querySelectorAll('.pad').forEach((e,i)=>{e.classList.toggle('active',i===index);e.setAttribute('aria-pressed',String(i===index))});document.querySelector('#pad-name').textContent=p.name;document.querySelector('#pad-port').textContent=p.port;document.querySelector('#pad-category').textContent=p.category;document.querySelector('#pad-description').textContent=p.description;document.querySelector('#pad-code').textContent=p.code;document.querySelector('#pad-footnote').textContent=p.note;}
selectPad(0);
document.querySelector('#copy-code').addEventListener('click',async e=>{const button=e.currentTarget;try{await navigator.clipboard.writeText(document.querySelector('#example-code').textContent);button.textContent='Copied';setTimeout(()=>button.textContent='Copy',1800)}catch{button.textContent='Select code to copy'}});
