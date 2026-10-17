#!/usr/bin/env python3
"""Encode the 11-second connection and underside reveal, with no end fade."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
frames=ROOT/'.build/cable'
for i in range(1,265):
    assert (frames/f'frame_{i:04d}.png').exists(),f'Missing frame {i}'
subprocess.run(['ffmpeg','-y','-framerate','24','-start_number','1','-i',str(frames/'frame_%04d.png'),'-frames:v','264','-vf','scale=out_color_matrix=bt709,fade=t=in:st=0:d=0.2','-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',str(ROOT/'renders/FireFLY-cable.mp4')],check=True)
snapshot=json.loads((ROOT/'manufacturing/ordered-castellated-2026-10-16.json').read_text())
for group in ['sha256','native_source_sha256']:
    for path,expected in snapshot[group].items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==expected,path
framing=json.loads((frames/'framing.json').read_text())
assert len(framing)==264
assert all(min(f['bounds'][:2])>=0 and max(f['bounds'][2:])<=1 for f in framing)
result={'frames':264,'duration_seconds':11,'resolution':[1920,1080],'still_resolution':[3200,1800],'ordered_files_unchanged':True,'board_in_frame_at_every_frame':True,'ending':'Fully lit underside hold; no fade-out','cable_model':'Original illustrative geometry, not physical fit certification'}
(ROOT/'renders/cable-validation.json').write_text(json.dumps(result,indent=2)+'\n')
