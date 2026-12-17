"""Run against the installed Trackpy 0.7 wheel, outside validation/reference."""
import argparse
import importlib.metadata as metadata
import json
import logging
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import scipy
import trackpy as tp
import trackpy_rs as rs
from trackpy.try_numba import NUMBA_AVAILABLE

from compare import canonical, movie
from paired import measure


def check_environment():
    logging.disable(logging.INFO)
    path = metadata.distribution("trackpy").locate_file("trackpy/__init__.py")
    assert tp.__version__ == "0.7" and Path(tp.__file__).samefile(path), tp.__file__


def compare(frames, radius, **kwargs):
    expected = canonical(tp.link_iter(frames, radius, **kwargs))
    assert canonical(rs.link_iter(frames, radius, **kwargs)) == expected


def checks():
    for dim in (2, 3):
        for seed in range(50):
            radius = (1., .8, 1.2)[:dim] if seed % 2 else 1.
            compare(movie(seed, dim, 40, 20), radius, memory=seed % 3)
    points = pd.read_csv(Path(__file__).resolve().parents[1] / "examples/bulk-water.csv")
    water = [g[["y", "x"]].to_numpy() for _, g in points.groupby("frame")]
    for radius in (2., 4., 8.):
        compare(water, radius)
    p = np.zeros((1, 2))
    for d in (.999999, 1., 1.000001):
        compare([p, p + [d, 0]], 1.)
    for memory in range(3):
        compare([(1, p), (4, p)], 1., memory=memory)
        compare([(1, p), (2, p[:0]), (4, p)], 1., memory=memory)
    line = np.column_stack((np.arange(16)*.8, np.zeros(16)))
    compare([np.vstack((line, [40,0])), np.vstack((line+.01, [40.9,0]))],
            1., adaptive_stop=.25, adaptive_step=.5)

    def drift(t, particles):
        return [a.pos + [2*(t-a.t), 0] for a in particles]

    compare([p, p+[2, 0], p+[4, 0]], .2, predictor=drift)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    check_environment()
    checks()
    if args.check_only:
        print("Trackpy 0.7 default equivalence checks passed")
    else:
        print(json.dumps(dict(
            machine=platform.machine(), os=platform.system(), python=platform.python_version(),
            numpy=np.__version__, pandas=pd.__version__, scipy=scipy.__version__,
            trackpy=tp.__version__, trackpy_rs=rs.__version__,
            numba=metadata.version("numba") if NUMBA_AVAILABLE else None,
            strategy="default", runs=[measure(d, strategy=None) for d in (2, 3)]
        ), indent=2))
