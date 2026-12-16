"""Synthetic flow with known identities. Render only the IDs inferred by Rust."""
import json
from pathlib import Path
import numpy as np
from trackpy_rs import link_iter

ROOT = Path(__file__).resolve().parents[1]
N = 180
COLORS = ["#65eed9","#80adff","#fbad74","#c490ff","#f5d268","#66ccf4"]

def generate():
    rng = np.random.default_rng(17)
    angles = np.arange(60)*2.3999632297
    radii = 0.065+np.sqrt(np.arange(60)/60)*.38
    frames, truth = [], []
    for t in range(N):
        a = angles + t*(.009+.019*(1-radii*2))
        r = radii + .009*np.sin(t*.065+angles)
        pts = np.column_stack((.5+r*np.cos(a),.5+r*np.sin(a)))
        pts += rng.normal(0,.0007,pts.shape)
        keep = np.ones(60,bool)
        if 76<=t<=78: keep[43]=False
        if 115<=t<=116: keep[32]=False
        if 140<=t<=144: keep[53]=False
        order = rng.permutation(np.flatnonzero(keep))
        truth.append(order)
        frames.append(pts[order])
    samples = {str(m):list(link_iter(frames,.06,memory=m)) for m in (0,2,5)}
    rows=[]
    for t,order in enumerate(truth):
        row=[]
        for j,i in enumerate(order):
            x,y = frames[t][j]
            row.append([round(x,6),round(y,6),int(i),*(run[t][1][j] for run in samples.values())])
        rows.append(row)
    counts=[len({p[k] for row in rows for p in row}) for k in [3,4,5]]
    assert counts==[63,62,60], counts
    assert all(len({p[5] for row in rows for p in row if p[2]==i})==1 for i in range(60))
    return dict(rows=rows,colors=COLORS,counts=counts)

if __name__=="__main__":
    data=generate()
    print(data["counts"])
    (ROOT/"docs"/"flow.js").write_text("const FLOW="+json.dumps(data,separators=(",",":"))+";\n")
