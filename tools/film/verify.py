"""Check the original video payload, audio levels and eight caption windows."""
import json
from pathlib import Path
import subprocess as sp
import sys
import numpy as np

movie = sys.argv[1] if len(sys.argv)>1 else "docs/trackpy-rs.mp4"
def decode(*args):
    return sp.check_output(["ffmpeg","-v","error","-xerror","-i",movie,*args,"-"])
streams = json.loads(sp.check_output(["ffprobe","-v","error","-show_streams","-of","json",movie]))["streams"]
v,a,s = streams
assert v["codec_name"]=="h264" and int(v["nb_frames"])==864 and float(v["duration"])==36
assert a["codec_name"]=="aac" and abs(float(a["duration"])-36)<.05 and s["codec_name"]=="mov_text"
assert decode("-map","0:v:0","-c","copy","-f","hash","-hash","sha256").decode().strip()=="SHA256=0df6154e949e335a5ac39689dae46c85ad56a6e60e923b8848673eb5a7025741"
decode("-map","0:v","-map","0:a","-f","null")
x=np.frombuffer(decode("-map","0:a","-ac","1","-ar","24000","-f","f32le"),dtype="<f4")[:864000]
assert len(x)==864000 and np.max(abs(x))<1
captions=decode("-map","0:s:0","-f","webvtt").decode().strip().split("\n\n")[1:]
cues=json.loads(Path(__file__).with_name("cues.json").read_text())
assert len(captions)==len(cues)==8
for i,(start,end,text) in enumerate(cues):
    interval,caption=captions[i].splitlines()
    assert [float(t.split(":")[-1]) for t in interval.split(" --> ")]==[start,end] and text==caption
    y=x[round(start*24000):round(end*24000)]
    db=20*np.log10(np.mean(y*y)**.5)
    active=np.flatnonzero(abs(y)>.015)
    first,last=start+active[0]/24000,start+active[-1]/24000
    assert db>-30 and start//9==i//2 and last<9*(1+i//2) and first-start<.25 and end-last<.3
    print(f"{i+1}: {first:.3f}–{last:.3f} s above threshold, {db:.2f} dBFS RMS")
