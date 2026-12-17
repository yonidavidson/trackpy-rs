# Trackpy-RS

Link a table or stream of 2D or 3D detections into trajectories. Python handles your arrays and DataFrames. Rust finds nearby candidates and resolves competing matches. This independent port covers Trackpy’s linking stage. Use your existing image detector to find positions first.

[Interactive experiment](https://yonidavidson.github.io/trackpy-rs/#explore) · [User guide](https://yonidavidson.github.io/trackpy-rs/guide.html) · [Notebook](https://github.com/yonidavidson/trackpy-rs/blob/main/examples/first-tracks.ipynb) · [Validation](https://github.com/yonidavidson/trackpy-rs/blob/main/validation/REPORT.md)

## Install

```sh
python -m pip install trackpy-rs
```

Use standard CPython 3.10 or newer. Prebuilt wheels cover Linux with glibc on x86-64 and ARM64, macOS on Intel and Apple silicon, and Windows on x86-64. Building from source requires a current Rust toolchain.

## Keep an ID across a missing frame

```python
import pandas as pd
import trackpy_rs as tp

points = pd.DataFrame({
    "frame": [0, 1, 3],
    "x": [1.0, 1.3, 1.6],
    "y": [0.0, 0.0, 0.0],
})
print(tp.link(points, search_range=1, memory=0).particle.tolist())  # [0, 0, 1]
print(tp.link(points, search_range=1, memory=1).particle.tolist())  # [0, 0, 0]
```

Frame 2 is missing. With one frame of memory, the last position stays eligible for matching. The distance limit still applies. No rows are created for missing observations.

## Stream 3D positions

```python
import numpy as np
from trackpy_rs import link_iter

movie = [(5, np.array([[0., 0., 0.]])),
         (7, np.array([[0.1, 0.2, 0.3]]))]
print(list(link_iter(movie, (0.5, 1., 1.), memory=1)))  # [(5, [0]), (7, [0])]
```

Use one radius per coordinate in the same order as the array. DataFrames default to y, x or z, y, x. For independent movies, use `link_many` to run multiple linkers concurrently.

This preview uses a strict distance cutoff and considers up to ten candidate sources per detection. Check ties and crowded regions on representative data before migrating. Predictors, custom metrics, adaptive search and image refinement are outside this release.

Trackpy-RS is independent of the [upstream Trackpy project](https://github.com/soft-matter/trackpy).
