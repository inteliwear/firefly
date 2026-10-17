#!/usr/bin/env python3
"""Generate local synthetic narration and exact chapter timing for the Blender tour."""
from pathlib import Path
import json,subprocess,math
ROOT=Path(__file__).resolve().parents[1]; BUILD=ROOT/'.build/walkthrough'; BUILD.mkdir(parents=True,exist_ok=True)
chapters=json.loads((ROOT/'scripts/walkthrough_chapters.json').read_text())
frame=1
for i,c in enumerate(chapters,1):
    speech=BUILD/f'{i:02}.txt';speech.write_text(c['narration'])
    audio=BUILD/f'{i:02}.aiff'
    subprocess.run(['say','-v','Samantha','-r','165','-f',str(speech),'-o',str(audio)],check=True)
    duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(audio)]))
    c.update(index=i,start=frame,audio=str(audio),audio_duration=duration,frames=math.ceil((duration+1.0)*24))
    c['end']=frame+c['frames']-1;frame=c['end']+1
    if i==8 or i==12:frame+=36
(BUILD/'timing.json').write_text(json.dumps(chapters,indent=2)+'\n')
print(f'{len(chapters)} chapters / {(frame-1)/24:.2f} seconds')
