"""Original ambient score and soft signal tones for the gap replay."""
import wave
import numpy as np
sr = 24000
audio = np.zeros((sr*136,2))

def note(t, duration, midi, volume=.1, pan=.5, attack=.03, pluck=False):
    start = round(sr*t)
    out = audio[start:start+round(sr*duration)]
    x = np.arange(len(out))/sr
    phase = 2*np.pi*440*2**((midi-69)/12)*x
    env = (1-np.exp(-x/attack))*np.minimum((duration-x)*3,1)
    if pluck:
        y = (np.sin(phase)+.31*np.sin(2.004*phase)*np.exp(-3*x)+.12*np.sin(3*phase))*np.exp(-4*x/duration)
    else:
        y = (np.sin(phase)+.55*np.sin(.998*phase)+.22*np.sin(phase*2.001))*np.sin(np.pi*x/duration)**1.6
    out += volume*(env*y)[:,None]*np.sqrt([1-pan,pan])

chords = [(38,45,57,64,66),(35,42,54,62,69),(31,43,59,62,66),(33,45,57,62,64),
          (35,42,54,61,69),(38,45,57,64,66),(31,43,55,59,66),(33,45,59,61,64),
          (31,43,57,62,66),(38,45,57,64,69)]
chords = chords[:4] + chords[5:8] + chords
for i,chord in enumerate(chords):
    for j,midi in enumerate(chord):
        note(max(0,i*8-2.2)+j*.094,12,midi,[.15,.1,.075,.072,.062][j],[.55,.48,.2,.8,.33][j],.7)
    for j,k in enumerate([2,4,3]):
        note(8*i+5.72+.68*j,3.6,chord[k]+12,.07,.3+.23*j,.04,True)
for t,n in [(0,74),(24,69),(27.9,62),(28.75,62),(29.6,62),(33.2,66),(38,61),(43.2,69),(46,76),(68.7,74),(73.5,81)]:
    note(t+24 if 24<=t<48 else (t+56 if t>=48 else t),1.6,n,.11,.5,.006,True)
audio *= np.clip((136-np.arange(sr*136)/sr)/2,0,1)[:,None]
with wave.open('.film/score.wav','wb') as f:
    f.setparams((2,2,sr,0,'NONE','NONE'))
    f.writeframes((audio*30000).astype('<i2').tobytes())
