"""Time the public streaming Python API, excluding generation and verification."""
import json, statistics, time, platform
import numpy as np
from trackpy_rs import link_iter
from pathlib import Path

def benchmark(dim):
    rng = np.random.default_rng(58)
    xyz = rng.uniform(-2,2,(1000,dim))*1000**(1/dim)
    frames = []
    for _ in range(100):
        xyz += rng.normal(0, .16, xyz.shape)
        frames.append(rng.permutation(xyz[rng.random(1000)>.1]))
    n = sum(map(len,frames))
    def run():
        return list(link_iter(frames,1.,memory=2))
    expected = run()
    assert all(len(ids)==len(set(ids))==len(frames[t]) for t,ids in expected)
    samples = []
    for _ in range(7):
        start = time.perf_counter()
        out = run()
        samples.append(time.perf_counter()-start)
        assert out==expected
    median = statistics.median(samples)
    return dict(dim=dim,detections=n,median_ms=round(median*1000,2),
                detections_per_second=round(n/median),seconds=samples)

if __name__ == "__main__":
    results = dict(machine=platform.machine(),python=platform.python_version(),
                   numpy=np.__version__,runs=[benchmark(d) for d in [2,3]])
    data = json.dumps(results,indent=2)

    print(data)
