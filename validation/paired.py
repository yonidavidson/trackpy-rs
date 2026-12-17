"""Interleave two public link_iter calls on identical, already generated inputs."""
import json
import platform
import statistics
import time

import numpy as np
import scipy
from compare import canonical, movie, reference, rust


def measure(dim, repeats=7, strategy="lsa"):
    frames = movie(58, dim, 1000, 100)
    engines = {"trackpy": reference, "trackpy_rs": rust}

    def run(key):
        options = {} if strategy is None else {"link_strategy": strategy}
        return list(engines[key](frames, 1., memory=2, **options))

    expected = canonical(run("trackpy"))
    assert len(expected) == len(frames)
    assert all(t == i and len(ids) == len(frames[i]) for i, (t, ids) in enumerate(expected))
    assert canonical(run("trackpy_rs")) == expected
    times = {key: [] for key in engines}
    for i in range(repeats):
        for key in (reversed(engines) if i % 2 else engines):
            start = time.perf_counter()
            result = run(key)
            elapsed = time.perf_counter() - start
            assert canonical(result) == expected, (key, dim, i)
            times[key].append(elapsed)
            del result
    return dict(dim=dim, detections=sum(map(len, frames)), seconds=times,
                median_ms={k: 1000 * statistics.median(v) for k, v in times.items()})


if __name__ == "__main__":
    print(json.dumps(dict(machine=platform.machine(), os=platform.system(),
                          python=platform.python_version(), numpy=np.__version__,
                          scipy=scipy.__version__, runs=[measure(d) for d in (2, 3)])))
