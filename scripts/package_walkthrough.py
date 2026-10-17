#!/usr/bin/env python3
"""Encode Blender chapter plates/flips into a narrated, chaptered 1080p walkthrough."""
from pathlib import Path
import json,subprocess,wave,textwrap,hashlib,shutil,sys
ROOT=Path(__file__).resolve().parents[1]; BUILD=ROOT/'.build/walkthrough'; OUT=ROOT/'renders'
chapters=json.loads((BUILD/'timing.json').read_text()); fps=24
segments=[]
def run(args):subprocess.run(args,check=True,stdout=subprocess.DEVNULL)
video=['-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-r','24','-video_track_timescale','24000']
for c in chapters:
    i=c['index'];clip=BUILD/f'clip-{i:02}.mp4';seconds=c['frames']/fps
    # Hold technical explanations still for comfortable reading. Brief fades mark chapter changes.
    filters=f"scale=out_color_matrix=bt709,fade=t=in:st=0:d=0.25,fade=t=out:st={seconds-.25:.6f}:d=0.25"
    run(['ffmpeg','-v','error','-y','-loop','1','-framerate','24','-i',str(BUILD/f'plate-{i:02}.png'),'-vf',filters,'-frames:v',str(c['frames']),*video,str(clip)])
    segments.append(clip)
    if i in (8,12):
        clip=BUILD/f'turn-{i:02}.mp4'
        if '--reuse-flips' in sys.argv:
            assert clip.exists(),f'Render the flip clip first: {clip}'
            info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','json',str(clip)]))
            assert int(info['streams'][0]['nb_frames'])==36
        else:
            run(['ffmpeg','-v','error','-y','-framerate','24','-start_number',str(c['end']+1),'-i',str(BUILD/f'flip-{i:02}-%05d.png'),'-frames:v','36','-vf','scale=out_color_matrix=bt709',*video,str(clip)])
        segments.append(clip)
    print(f'Encoded chapter {i}/14',flush=True)
concat=BUILD/'concat.txt';concat.write_text(''.join(f"file '{p}'\n" for p in segments))
run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(concat),'-c','copy',str(BUILD/'silent.mp4')])
# Exactly 2000 audio samples per video frame avoids drift across the long tour.
master=bytearray(chapters[-1]['end']*2000*2)
for c in chapters:
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',c['audio'],'-ar','48000','-ac','1','-f','s16le','pipe:1'])
    start=(c['start']-1+8)*2000*2
    assert start+len(pcm)<c['end']*2000*2
    master[start:start+len(pcm)]=pcm
with wave.open(str(BUILD/'narration.wav'),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes(master)
def stamp(seconds,comma=False):
    ms=round(seconds*1000); h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02}{"," if comma else "."}{ms:03}'
srt=[];transcript=['FIREFLY — COMPLETE WALKTHROUGH','Synthetic narration: Kokoro-82M v1.0, Heart (af_heart).','Source: the ordered 10 mm castellated PCB and the local Arduino development support.','']
meta=[';FFMETADATA1','title=FireFLY — Complete walkthrough','comment=Kokoro Heart synthetic narration; hardware development preview.']
for c in chapters:
    start=(c['start']-1)/fps;end=c['end']/fps
    meta += ['[CHAPTER]','TIMEBASE=1/1000',f'START={round(start*1000)}',f'END={round(end*1000)}',f"title={c['index']:02} — {c['title']}"]
    transcript += [f"{stamp(start)[:8]}  {c['index']:02} / {c['title'].upper()}",c['spec'],'',c['body'],'',c['note'],'','Narration:',c['narration'],'']
    # Short readable subtitle cues, proportionally timed to each synthesized paragraph.
    words=c['narration'].split();groups=[words[n:n+12] for n in range(0,len(words),12)];done=0
    for group in groups:
        a=start+8/fps+c['audio_duration']*done/len(words);done+=len(group)
        b=start+8/fps+c['audio_duration']*done/len(words)
        srt += [str(sum(1 for l in srt if ' --> ' in l)+1),stamp(a,True)+' --> '+stamp(b,True),'\n'.join(textwrap.wrap(' '.join(group),46)),'']
sub=OUT/'FireFLY-walkthrough.srt';sub.write_text('\n'.join(srt))
(OUT/'FireFLY-walkthrough-transcript.txt').write_text('\n'.join(transcript)+'\n')
metadata=BUILD/'chapters.txt';metadata.write_text('\n'.join(meta)+'\n')
movie=OUT/'FireFLY-walkthrough.mp4'
run(['ffmpeg','-v','error','-y','-i',str(BUILD/'silent.mp4'),'-i',str(BUILD/'narration.wav'),'-i',str(sub),'-i',str(metadata),'-map','0:v','-map','1:a','-map','2:s','-map_metadata','3','-map_chapters','3','-c:v','copy','-c:a','aac','-b:a','160k','-af','loudnorm=I=-16:TP=-1.5:LRA=11','-c:s','mov_text','-metadata:s:s:0','language=eng','-movflags','+faststart',str(movie)])
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_chapters','-of','json',str(movie)]))
v=next(s for s in probe['streams'] if s['codec_type']=='video')
assert v['width']==1920 and v['height']==1080 and int(v['nb_read_frames'])==chapters[-1]['end']
assert len(probe['chapters'])==14
assert any(s['codec_type']=='audio' for s in probe['streams']) and any(s['codec_type']=='subtitle' for s in probe['streams'])
run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'])
record=json.loads((ROOT/'manufacturing/ordered-castellated-2026-10-16.json').read_text())
for group in ['sha256','native_source_sha256']:
    for p,h in record[group].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,p
features=set(f for c in chapters for f in c['features'])
assert {'U1','D1','D2','D3','Q1','SW1','R1','R2','R3','R4','C1','C2','J1','E1'}<=features
(OUT/'walkthrough-validation.json').write_text(json.dumps({'duration_seconds':chapters[-1]['end']/fps,'frames':int(v['nb_read_frames']),'resolution':[1920,1080],'chapters':14,'audio':'Synthetic narration, Kokoro-82M v1.0, Heart (af_heart)','subtitles':'English, selectable; approximate cue timing','component_coverage':sorted(features),'ordered_files_unchanged':True},indent=2)+'\n')
shutil.copyfile(BUILD/'plate-01.png',OUT/'FireFLY-walkthrough-cover.png')
print('COMPLETE:',movie,flush=True)
