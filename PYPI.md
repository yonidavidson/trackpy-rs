# Trackpy-RS

Link a table or stream of 2D or 3D detections into trajectories. Python handles your arrays and DataFrames. Rust finds nearby candidates and resolves competing matches. This independent port covers Trackpy’s linking stage. Use your existing image detector to find positions first.

[Interactive experiment](https://yonidavidson.github.io/trackpy-rs/#explore) · [User guide](https://yonidavidson.github.io/trackpy-rs/guide.html) · [Notebook](https://github.com/yonidavidson/trackpy-rs/blob/main/examples/first-tracks.ipynb) · [Validation](https://github.com/yonidavidson/trackpy-rs/blob/main/validation/REPORT.md)

## Install

```sh
python -m pip install --upgrade trackpy-rs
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

## Migrating from 0.1.0

- A point exactly on the radius is eligible. Frame numbers must be whole numbers in the signed 64-bit range. Fractional times raise an error.
- Numbered streams now count each supplied array as one observation, as in Trackpy 0.7. Pass `gap_policy="frames"` to keep the 0.1.0 behavior. Tables and direct `Linker.step` calls still count skipped numbers. Explicit empty arrays consume memory in both modes.
- Try `predictor(t, particles)` to predict motion before linking, `adaptive_stop` with `adaptive_step` to shrink crowded searches, or `dist_func(a, b)` for a custom distance. [Runnable examples and limits](https://yonidavidson.github.io/trackpy-rs/guide.html#motion).

This alpha uses linear assignment and keeps up to ten sources per detection. Ties, near-boundary distances and dense scenes can produce different tracks. Verify identities on representative data before drawing scientific conclusions.

## Does it follow the right cell?

On independently annotated [red blood cell videos](https://doi.org/10.3390/data8060106), a 16-pixel search recovered 14,853 of 14,912 adjacent links in a U-shaped channel but only 909 of 5,460 in faster flow through slits. A 20-pixel drift estimate raised the second count to 5,197 at the same radius. These exploratory checks start from annotated positions. [Methods, errors and comparisons with PyPI Trackpy 0.7](https://github.com/yonidavidson/trackpy-rs/blob/main/validation/REPORT.md)

Trackpy-RS is an independent, AI-assisted port of the linking stage of [Trackpy](https://github.com/soft-matter/trackpy). Image detection and refinement stay with your existing tools.

## License

The original implementation is licensed under BSD-3-Clause. Both the license and upstream Trackpy notice are included in the distribution.
