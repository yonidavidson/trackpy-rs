"""Decode the full movie and check picture, sound and caption timing."""
import json
from pathlib import Path
import subprocess as sp
import sys
import numpy as np

movie = sys.argv[1] if len(sys.argv)>1 else "docs/trackpy-rs.mp4"
def decode(*args):
    return sp.check_output(["ffmpeg","-v","error","-xerror","-i",movie,*args,"-"])

def seconds(stamp):
    return sum(float(x)*60**i for i,x in enumerate(reversed(stamp.split(":"))))

v,a,s = json.loads(sp.check_output(["ffprobe","-v","error","-show_streams","-of","json",movie]))["streams"]
assert v["codec_name"]=="h264" and int(v["nb_frames"])==3264 and float(v["duration"])==136
assert (v["width"],v["height"])==(1600,900)
assert a["codec_name"]=="aac" and abs(float(a["duration"])-136)<.05 and s["codec_name"]=="mov_text"
decode("-map","0:v","-map","0:a","-f","null")
x=np.frombuffer(decode("-map","0:a","-ac","2","-ar","24000","-f","f32le"),dtype="<f4").reshape(-1,2)[:3264000]
print("Stereo sample count and peak",len(x),np.abs(x).max())
assert 0<=3264000-len(x)<1024 and np.max(abs(x))<1
cues=json.loads(Path(__file__).with_name("cues.json").read_text())
transcript=Path(__file__).with_name("narration.txt").read_text().replace('Track pie','Trackpy')
assert ' '.join(c[2] for c in cues)==' '.join(transcript.split())
for source in (decode("-map","0:s:0","-f","webvtt").decode(), Path('docs/trackpy-rs.vtt').read_text()):
    captions=source.strip().split("\n\n")[1:]
    assert len(captions)==len(cues)
    for (start,end,text),block in zip(cues,captions):
        interval,caption=block.splitlines()
        assert all(abs(seconds(t)-want)<.003 for t,want in zip(interval.split(" --> "),[start,end]))
        assert text==caption and 0<=start<end<=136
        y=x[round(start*24000):round(end*24000)]
        assert np.mean(y*y)**.5>.018, (text, np.mean(y*y)**.5)
print(f"3264 frames, stereo mix and {len(cues)} caption windows verified")
