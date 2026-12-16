"""Reproduce the original Kokoro render. Run from the repository root."""
import os
os.environ["OMP_NUM_THREADS"] = "3"
import json
import wave
from pathlib import Path
import numpy as np
from kokoro_onnx import Kokoro

src = Path(__file__).resolve().parent
root = Path(".film")
k = Kokoro(str(root/"kokoro-v1.0.onnx"), str(root/"voices-v1.0.bin"))
assert "af_heart" in k.get_voices()
lines = [scene.splitlines() for scene in (src/"narration.txt").read_text().strip().split("\n\n")]
assert len(lines) == 4 and all(len(pair) == 2 for pair in lines)
rate = 24000
track = np.zeros(36*rate)
cues = []
for i, pair in enumerate(lines):
    samples = []
    for text in pair:
        y, sr = k.create(text, voice="af_heart", speed=1.02, lang="en-us")
        assert sr == rate and np.max(abs(y)) > .03
        ix = np.where(abs(y) > .006)[0]
        y = y[max(0, ix[0]-1200):ix[-1]+2400]
        samples.append(y)
    speed = max(1, sum(map(len, samples))/rate/7.68)
    t = 9*i+.42
    for text, y in zip(pair, samples):
        z = np.interp(np.arange(0, len(y), speed), np.arange(len(y)), y)
        off = round(t*rate)
        track[off:off+len(z)] = z*.83/max(abs(z))
        end = (off+len(z))/rate
        cues.append([round(t, 3), round(end, 3), text.replace("I D", "ID")])
        t = end+.32
    assert end < 9*(i+1)-.3
with wave.open(str(root/"voice.wav"), "wb") as w:
    w.setparams((1, 2, rate, 0, "NONE", "NONE"))
    w.writeframes((track*32767).astype("<i2").tobytes())
(root/"cues.json").write_text(json.dumps(cues, indent=2)+"\n")
def stamp(t):
    return f"00:00:{t:06.3f}"
(root/"voice.vtt").write_text("WEBVTT\n\n"+"".join(
    f"{stamp(a)} --> {stamp(b)}\n{txt}\n\n" for a,b,txt in cues))
print("Generated timings match original:", cues == json.loads((src/"cues.json").read_text()))
