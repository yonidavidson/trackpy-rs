"""Reproduce the original Kokoro render. Run from the repository root."""
import os
os.environ["OMP_NUM_THREADS"] = "3"
import json
import re
import wave
from pathlib import Path
import numpy as np
from kokoro_onnx import Kokoro

src = Path(__file__).resolve().parent
root = Path(".film")
k = Kokoro(str(root/"kokoro-v1.0.onnx"), str(root/"voices-v1.0.bin"))
assert "af_heart" in k.get_voices()
lines = [re.split(r"(?<=[.?]) ", scene) for scene in (src/"narration.txt").read_text().strip().split("\n\n")]
assert len(lines) == 17
rate = 24000
track = np.zeros(8*len(lines)*rate)
cues = []
for i, pair in enumerate(lines):
    samples = []
    for text in pair:
        y, sr = k.create(text, voice="af_heart", speed=1.03, lang="en-us")
        assert sr == rate and np.max(abs(y)) > .03
        ix = np.where(abs(y) > .006)[0]
        y = y[max(0, ix[0]-1200):ix[-1]+2400]
        samples.append(y)
    speed = max(1, sum(map(len, samples))/rate/(7.3-.19*(len(pair)-1)))
    print(i, round(speed, 3), flush=True)
    t = 8*i+.32
    for text, y in zip(pair, samples):
        z = np.interp(np.arange(0, len(y), speed), np.arange(len(y)), y)
        off = round(t*rate)
        track[off:off+len(z)] = z*.83/max(abs(z))
        end = (off+len(z))/rate
        text = text.replace("Track pie", "Trackpy")
        if len(text) > 65:
            mid = min((m.start() for m in re.finditer(" ", text)),
                      key=lambda p: abs(p-len(text)/2) - 12*(text[p-1] == ","))
            split = t+(end-t)*mid/len(text)
            cues.append([round(t,3),round(split,3),text[:mid]])
            text = text[mid+1:]
            t = split
        cues.append([round(t,3),round(end,3),text])
        t = end+.19
    assert end < 8*(i+1)-.25
with wave.open(str(root/"voice.wav"), "wb") as w:
    w.setparams((1, 2, rate, 0, "NONE", "NONE"))
    w.writeframes((track*32767).astype("<i2").tobytes())
(root/"cues.json").write_text(json.dumps(cues, indent=2)+"\n")
def stamp(t):
    return f"00:{int(t//60):02}:{t%60:06.3f}"
(root/"voice.vtt").write_text("WEBVTT\n\n"+"".join(
    f"{stamp(a)} --> {stamp(b)}\n{txt}\n\n" for a,b,txt in cues))
