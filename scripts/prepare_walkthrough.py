#!/usr/bin/env python3
"""Generate Kokoro Heart narration locally and retime the walkthrough chapters.
Requires kokoro-onnx, misaki[en], soundfile; model files in .build/tts-models/.
"""
from pathlib import Path
import json,math,re,sys
from importlib.util import find_spec
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from misaki import en,espeak
ROOT=Path(__file__).resolve().parents[1]; BUILD=ROOT/'.build/walkthrough'; BUILD.mkdir(parents=True,exist_ok=True)
MODEL=ROOT/'.build/tts-models'
kokoro=Kokoro(str(MODEL/'kokoro-v1.0.onnx'),str(MODEL/'voices-v1.0.bin'))
if find_spec('en_core_web_sm') is None:
    raise RuntimeError('Install scripts/requirements-narration.txt in this Python environment first.')
g2p=en.G2P(british=False,fallback=espeak.EspeakFallback(british=False))
chapters=json.loads((ROOT/'scripts/walkthrough_chapters.json').read_text())
frame=1
for i,c in enumerate(chapters,1):
    if '--sample' in sys.argv and i>1:break
    text=c['narration']
    # Explicit spoken forms keep part names and pin aliases intelligible.
    spoken=text.replace('USB','U S B').replace('PCB','P C B').replace('LEDs','L E D’s').replace('LED driver','L E D driver').replace('MOSFET','moss fet')
    phonemes,tokens=g2p(spoken)
    assert '❓' not in phonemes,[(t.text,t.phonemes) for t in tokens if not t.phonemes]
    samples,rate=kokoro.create(phonemes,voice='af_heart',speed=.96,lang='en-us',is_phonemes=True,sentence_pause=.22)
    assert np.isfinite(samples).all() and np.max(np.abs(samples))>0.02
    audio=BUILD/f'{i:02}-heart.wav';sf.write(str(audio),samples,rate,subtype='PCM_16')
    duration=len(samples)/rate
    c.update(index=i,start=frame,audio=str(audio),audio_duration=duration,frames=math.ceil((duration+1.0)*24))
    c['end']=frame+c['frames']-1;frame=c['end']+1
    if i==8 or i==12:frame+=36
    print(f'{i:02}: {duration:.2f}s — {c["title"]}',flush=True)
if '--sample' not in sys.argv:
    (BUILD/'timing.json').write_text(json.dumps(chapters,indent=2)+'\n')
    print(f'{len(chapters)} chapters / {(frame-1)/24:.2f} seconds')
