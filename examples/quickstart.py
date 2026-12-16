"""Run inside the project environment. Requires no observations or network."""
import numpy as np
import pandas as pd
import trackpy_rs as tp

detections = pd.DataFrame({"frame":[0,1,3], "x":[1.,1.3,1.6], "y":[0.,0.,0.]})
without = tp.link(detections, 1., memory=0)
with_gap = tp.link(detections, 1., memory=1)
assert without.particle.tolist() == [0,0,1]
assert with_gap.particle.tolist() == [0,0,0]
print(with_gap)

frames = [np.array([[0.,0.,0.]]), np.empty((0,3)), np.array([[0.1,0.2,0.3]])]
tracks = list(tp.link_iter(frames, (0.5,1.,1.), memory=1))
assert tracks == [(0,[0]),(1,[]),(2,[0])]
print(tracks)
