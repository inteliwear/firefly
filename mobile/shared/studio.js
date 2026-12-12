'use strict';
const $ = id => document.getElementById(id);
const initial = `#include <Arduino.h>\n\nstatic uint32_t nextToggle;\nstatic bool high;\n\nvoid setup() {\n  pinMode(REFERENCE_LED_PB12, OUTPUT);\n  nextToggle = millis() + 500;\n}\n\nvoid loop() {\n  if ((int32_t)(millis() - nextToggle) >= 0) {\n    high = !high;\n    digitalWrite(REFERENCE_LED_PB12, high);\n    nextToggle += 500;\n  }\n  FireFLY.sleepFor(1);\n}\n`;
let seq = 0, pending = new Map(), info = {platform:'preview', directUsb:false};
let build = null, proposal = null, busy = false, boards = [], drives = [], edited = false;
window.ffResolve = (id, value) => {
  const request = pending.get(id); if (!request) return;
  pending.delete(id); clearTimeout(request.timer);
  value.error ? request.reject(new Error(value.error)) : request.resolve(value.result);
};
window.ffUsbChanged = () => { if (!busy) { refreshDrive().catch(showError); if(info.directUsb)scan().catch(showError); } };
function native(method, args = {}) {
  return new Promise((resolve, reject) => {
    const id = ++seq;
    const timer = setTimeout(() => { pending.delete(id); reject(new Error('Operation timed out. Reconnect the board and try again.')); }, 900000);
    pending.set(id, {resolve, reject, timer});
    const message = JSON.stringify({id, method, args});
    if (window.FireflyNative) window.FireflyNative.postMessage(message);
    else if (window.webkit?.messageHandlers?.firefly) window.webkit.messageHandlers.firefly.postMessage(message);
    else FireflyWeb.call(method,args).then(result=>window.ffResolve(id,{result}),error=>window.ffResolve(id,{error:error.message}));
  });
}
function say(title, detail, error = false) {
  $('state').textContent = title; $('log').textContent = detail;
  $('stateDot').style.background = error ? '#ffabac' : '#b3e6ce';
}
function showError(error) { say('Needs attention', error.message || String(error), true); }
function selectedDrive() { return drives.find(d => d.id === $('driveSelect').value); }
function selected() { return boards.find(b => b.id === $('devices').value); }
function controls() {
  ['build','askAgent','scan','factory','upload','export','filesUpload','filesFactory','applyAgent','usbPermission','chooseDrive','driveAccess','refreshDrive','driveSelect'].forEach(id => $(id).disabled = busy);
  $('export').disabled = busy || !build?.ok;
  $('filesUpload').disabled = busy || !build?.ok || (info.mountedDrive && !selectedDrive());
  $('filesFactory').disabled = busy || (info.mountedDrive && !selectedDrive());
  $('upload').disabled = busy || !build?.ok || !selected()?.serial;
  $('factory').disabled = busy || !selected()?.serial;
}
async function task(action) {
  if (busy) return; busy = true; controls();
  try { await action(); } catch (error) { showError(error); }
  finally { busy = false; controls(); }
}
function saveWorkspace() {
  if(info.platform==='ios'||info.platform==='android')native('saveWorkspace',{source:$('source').value,profile:$('profile').value,aiEndpoint:$('aiEndpoint').value,aiModel:$('aiModel').value}).catch(()=>{});
}
function changed() {
  localStorage.setItem('firefly.source', $('source').value);
  localStorage.setItem('firefly.profile', $('profile').value);
  $('sourceSize').textContent = new TextEncoder().encode($('source').value).length + ' B';
  saveWorkspace();
  build = null; $('buildInfo').textContent = 'Sketch changed. Build it before uploading.'; controls();
}
function showBuild(value) {
  build = value.ok ? value : null;
  if (value.ok) {
    $('buildInfo').textContent = `${value.applicationBytes.toLocaleString()} / 38,656 bytes · ${value.blocks} UF2 blocks\nSHA-256 ${value.sha256}`;
    say('Build ready', value.log + '\nApplication UF2 only. Ready to export or upload.');
  } else say('Build needs a fix', value.log, true);
  controls();
}
async function scan() {
  const result = await native('usbList');
  const previous = $('devices').value;
  boards = result.devices.map(b => ({...b, id:String(b.id ?? b.serial)}));
  $('devices').replaceChildren(new Option('Choose your board', ''), ...boards.map(b => new Option(`${b.name} · ${b.serial || 'USB access required'}`, b.id)));
  if (boards.some(b => b.id === previous)) $('devices').value = previous;
  else if (boards.length === 1) $('devices').value = boards[0].id;
  $('usbPermission').hidden = info.platform !== 'android' || !selected() || !!selected().serial;
  controls(); say(boards.length ? 'Board found' : 'No board found', boards.length ? 'Select the board to upload or enter factory recovery.' : 'Connect a runtime board using a USB data cable, then try again.');
}
async function refreshDrive() {
  if(!info.mountedDrive)return;
  const result=await native('driveStatus'), previous=$('driveSelect').value;
  drives=result.drives;
  $('driveSelect').replaceChildren(new Option(drives.length?'Choose your USB drive':'No drive connected',''),...drives.map(d=>new Option(d.name,d.id)));
  if(drives.some(d=>d.id===previous))$('driveSelect').value=previous;
  else if(drives.length===1)$('driveSelect').value=drives[0].id;
  $('driveStatus').textContent=result.detail;
  $('driveAccess').hidden=!result.needsAccess;
  $('chooseDrive').textContent=info.platform==='ios'?'Choose USB folder':'Choose USB folder instead';
  controls();
}
document.querySelectorAll('[data-tab]').forEach(button => button.onclick = () => {
  document.querySelectorAll('[data-tab]').forEach(b => b.classList.toggle('active', b === button));
  ['code','agent','device'].forEach(name => $(name+'Panel').hidden = name !== button.dataset.tab);
  if(button.dataset.tab==='device')refreshDrive().catch(showError);
});
$('source').value = localStorage.getItem('firefly.source') || initial;
$('profile').value = localStorage.getItem('firefly.profile') || 'reference-3v3';
$('aiEndpoint').value = localStorage.getItem('firefly.aiEndpoint') || '';
$('aiModel').value = localStorage.getItem('firefly.aiModel') || '';
['aiEndpoint','aiModel'].forEach(id => $(id).onchange = () => { localStorage.setItem('firefly.'+id,$(id).value);saveWorkspace(); });
$('source').oninput = () => { edited=true;changed(); };
$('profile').onchange = () => { proposal = null; $('proposal').hidden = true; changed(); say('Board profile changed', 'Check that the sketch uses pins supported by this board.'); };
$('settingsButton').onclick = () => $('settings').showModal();
$('closeSettings').onclick = () => $('settings').close();
$('build').onclick = () => task(async () => {
  const source = $('source').value, profile = $('profile').value;
  say('Building on this device', 'Loading the bundled Clang compiler…');
  const value = await FireflyBuild.build(source,profile,message=>say('Building on this device',message));
  if (source !== $('source').value || profile !== $('profile').value) throw new Error('Sketch changed during the build. Build again to upload the current source.');
  showBuild(value);
});
$('export').onclick = () => task(async () => {
  const result = await native('export', {base64:build.uf2, name:'Sketch.uf2'});
  say(result.status === 'cancelled' ? 'Export cancelled' : 'UF2 exported', result.detail || 'Choose the mounted FIREFLY drive in Files to copy it over USB. Export does not verify installation.');
});
$('filesUpload').onclick = () => task(async () => {
  const result=await native(info.mountedDrive?'driveUpload':'export',{base64:build.uf2,drive:selectedDrive()?.id});
  say(result.status==='cancelled'?'Write cancelled':'UF2 sent to USB drive',result.detail);
  await refreshDrive();
});
$('filesFactory').onclick = () => task(async () => {
  const result = await native(info.mountedDrive?'driveFactory':'exportFactory',{drive:selectedDrive()?.id});
  say(result.status === 'cancelled' ? 'Write cancelled' : 'Factory command sent',result.detail);
  await refreshDrive();
});
$('chooseDrive').onclick=()=>task(async()=>{const result=await native('driveChoose');await refreshDrive();say(result.status==='cancelled'?'Folder selection cancelled':'USB folder selected',result.detail||'The previous folder is unchanged.');});
$('driveAccess').onclick=()=>task(async()=>{await native('drivePermission');say('Enable drive access','Allow FireFLY Studio to manage files in Android settings, then return. The app finds mounted FireFLY drives automatically.');});
$('refreshDrive').onclick=()=>task(refreshDrive);
$('driveSelect').onchange=controls;
$('askAgent').onclick = () => task(async () => {
  const source = $('source').value, profile = $('profile').value;
  say('Agent is coding', 'Writing a proposal and checking it with the compiler. Build failures are sent back for up to three attempts.');
  if (!$('prompt').value.trim()) throw new Error('Describe what you want the agent to build.');
  if (!$('aiEndpoint').value.trim() || !$('aiModel').value.trim()) throw new Error('Add your AI endpoint and model in Agent settings first.');
  const sdk = await FireflyBuild.sdk();
  const reply = await FireflyAgent.run({source, profile, prompt:$('prompt').value, sdk,
    request: messages => native('agentHttp', {endpoint:$('aiEndpoint').value.trim(),apiKey:$('aiKey').value,body:{model:$('aiModel').value.trim(),messages}}),
    compile: (source,profile) => FireflyBuild.build(source,profile,message=>say('Checking agent proposal locally',message)),
    progress: attempt => say('Agent is fixing the build', 'Compiler feedback sent to your endpoint. Attempt '+attempt+' of 3.')
  });
  proposal = {...reply, original:source, profile};
  $('agentSummary').textContent = `${reply.summary}\n${reply.build.ok ? 'Build passed' : 'Build failed'} · ${reply.attempts} attempt(s)`;
  $('agentSource').textContent = reply.source; $('proposal').hidden = false;
  say('Proposal ready to review', reply.build.ok ? 'Review the proposed sketch, then apply it. Upload is a separate action.' : reply.build.log);
});
$('applyAgent').onclick = () => {
  if (!proposal) return;
  if (proposal.original !== $('source').value || proposal.profile !== $('profile').value) return showError(new Error('The sketch changed after this proposal. Ask the agent again to preserve your edits.'));
  $('source').value = proposal.source; changed(); showBuild(proposal.build);
  $('proposal').hidden = true; proposal = null;
  document.querySelector('[data-tab="code"]').click();
};
$('scan').onclick = () => task(scan);
$('devices').onchange = () => { $('usbPermission').hidden = info.platform !== 'android' || !selected() || !!selected().serial; controls(); };
$('usbPermission').onclick = () => task(async () => { await native('usbPermission', {device:selected().id}); say('USB permission requested', 'Allow access in the Android system dialog, then find boards again.'); });
$('upload').onclick = () => task(async () => {
  const board = selected(), artifact = build;
  say('Uploading sketch', 'Sending validated UF2 blocks to ' + board.serial + '…');
  const result = await native('usbUpload', {serial:board.serial, base64:artifact.uf2});
  say('USB transfer completed', result.detail);
});
$('factory').onclick = () => task(async () => {
  const serial = selected().serial;
  await native('usbFactory',{serial});
  say('Factory bootloader requested', `Runtime disconnected for ${serial}. Start WCH ISP promptly. Recovery was requested; enumeration is not verified here.`);
  boards = []; $('devices').replaceChildren(new Option('Runtime disconnected', ''));
});
changed();
native('info').then(value => {
  info = value;
  if(value.workspace&&!edited){for(const id of ['source','profile','aiEndpoint','aiModel'])if(typeof value.workspace[id]==='string')$(id).value=value.workspace[id];changed();}
  document.documentElement.classList.add("platform-"+value.platform);
  $('directControls').hidden = !info.directUsb;
  $('driveControls').hidden=!info.mountedDrive;
  $('usbExplanation').textContent=info.platform==='ios'
    ? 'Connect your board and choose its FIREFLY USB folder once. Uploads then write straight to the remembered folder.'
    : info.platform==='android'
    ? 'Connect your board. With drive access enabled, mounted FIREFLY drives appear automatically. You can also grant access to just the USB folder.'
    : 'Export the locally built UF2 to your FIREFLY drive, or use direct USB where supported.';
  if(!info.mountedDrive){$('filesUpload').textContent='Save UF2 to drive';$('filesFactory').textContent='Save factory command';$('driveHelp').textContent='Choose FIREFLY in the save dialog. File export does not verify installation.';}
  refreshDrive().catch(showError);
  controls();
}).catch(() => {
  $('usbExplanation').textContent = 'Export the locally built UF2 and copy it to your FIREFLY drive.';
});
