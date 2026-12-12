'use strict';
// Provider-neutral Chat Completions adapter. Credentials stay in the native app.
globalThis.FireflyAgent = {
  async run({source, profile, prompt, sdk, request, compile, progress = () => {}}) {
    const messages = [
      {role:'system',content:'You write cooperative FireFLY Arduino C++ sketches. Return one JSON object with source (complete sketch) and summary. No markdown fences. Use only this SDK. loop must yield with FireFLY.sleepFor; do not block. REFERENCE_LED_PB12 works only on reference-3v3. Do not upload firmware. Profile: '+profile+'\nSDK:\n'+sdk},
      {role:'user',content:prompt+'\nCurrent sketch:\n'+source}
    ];
    let reply;
    for (let attempt=1; attempt<=3; attempt++) {
      const answer = await request(messages);
      const content = answer.choices?.[0]?.message?.content;
      if (typeof content !== 'string') throw new Error('AI endpoint must return Chat Completions choices[0].message.content.');
      let candidate;
      try { candidate = JSON.parse(content.replace(/^```(?:json)?\s*/,'').replace(/\s*```$/,'')); }
      catch { throw new Error('Agent did not return valid JSON with source and summary. Try a model that follows JSON instructions.'); }
      if (typeof candidate.source !== 'string' || typeof candidate.summary !== 'string' || candidate.source.length > 49152)
        throw new Error('Agent response must include source (up to 48 KiB) and summary.');
      const checked = await compile(candidate.source, profile);
      reply = {...candidate,build:checked,attempts:attempt};
      if (checked.ok) break;
      if (attempt < 3) {
        messages.push({role:'assistant',content},{role:'user',content:'Fix the compiler errors and return the complete JSON proposal:\n'+checked.log});
        progress(attempt+1);
      }
    }
    return reply;
  }
};
