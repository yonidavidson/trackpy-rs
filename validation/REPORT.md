# Particle linking validation

## Paired comparison

The two Python streaming APIs produced identical trajectory membership on the two benchmark movies, after renaming IDs in order of first appearance. [Original run](https://github.com/yonidavidson/trackpy-rs/actions/runs/49913706548) · [All samples](paired.json) · [Timing code](paired.py)

| Dimensions | Detections | Trackpy median | Trackpy-RS median | Ratio |
|---|---:|---:|---:|---:|
| 2D | 90,007 | 980.19 ms | 36.49 ms | 26.9× |
| 3D | 89,940 | 1,009.71 ms | 62.84 ms | 16.1× |

Run f630089 on Linux x86-64 used Rust 1.100.1 in release mode, Python 3.12.16, NumPy 2.5.5 and SciPy 1.18.1. The [reference](reference/) uses the linking modules pinned at [15dda52](https://github.com/soft-matter/trackpy/tree/15dda52abf8df856331ef525beca5474817db84a), with SciPy neighbor search and linear sum assignment. This comparison covers that implementation and strategy. No Numba hybrid timing is claimed.

Seed 58 generates 1,000 synthetic moving points for 100 frames per dimension, with Gaussian steps of standard deviation 0.16, random 10% omissions and shuffled detection order. Each engine received the same arrays, radius 1 and memory 2. After one warmup per engine the benchmark alternated which went first over seven repetitions. Each timed call includes Python iteration, linking and conversion to a list. The clock excludes data generation and validation. Each result was checked against the reference, including unique IDs within each frame. Ratios use unrounded medians.

These are two examples on one runner. They measure linking, with no image detection, disk I/O or feature refinement. Times can vary substantially with ambiguity, density and hardware. The [earlier standalone baseline](results.json) used a different arm64 Mac and measured only Trackpy-RS. Its numbers should stay separate.

## Repeat the checks

After [building from source](../README.md#try-it-from-source), run in the same shell from the repository root.

```sh
python -m pip install scipy PyYAML looseversion
sh tools/check.sh
export PYTHONPATH="$PWD/python:$PWD/validation/reference"
python validation/paired.py
python tests/artifacts.py
node tests/site.js
```

The scripts print new samples and preserve the recorded run. The browser test requires Chrome and the Python Playwright package. Serve the site with `python -m http.server 8000 --directory docs` and run `python tests/browser.py` in a separate terminal. The [film checks](../tools/film/) use FFmpeg and FFprobe.

## Independent checks

- One Rust test checks 2,000 small rectangular assignment matrices against exhaustive enumeration of assignments. Entries are multiples of 1/16. This tests optimal cost independently of the upstream code.
- Seven Python unit tests cover the missing-link penalty, memory across integer frame gaps, empty frames, axis scaling, invalid inputs, ties and cutoff behavior, and parallel execution of independent movies.
- For each dimension, seeds 0 through 49 generate 20 frames of 40 moving points before random omissions. Memory cycles through zero, one and two. Odd seeds use per-axis radii. Both implementations receive the same shuffled detections. Each frame must have unique IDs. IDs are normalized in order of first appearance before comparing every detection. All 100 sequences matched.
- The offline comparator uses upstream Trackpy's recursive solver and subnet and memory code. It loads selected utility functions and substitutes an exhaustive NumPy neighbor query for SciPy cKDTree. No timing comparison uses this adapter.
- The two-frame [microscopy example](../examples/water.py) measures links at radii 2, 4 and 8 pixels. The detector is independent of the package. The example compares trajectory membership to the reference with SciPy. There are no ground-truth identities for these frames.
- The interactive experiment shuffles 60 known identities over 180 frames and removes ten observations. At radius 0.060, memory 0, 2 and 5 yield 63, 62 and 60 IDs. The browser test compares every WebAssembly assignment with native output at those settings. The selected three-frame gap also reconnects at memory 3. IDs in the export come from the active run.

## Limits

Agreement with a reference cannot establish physical accuracy. A nearby particle can claim the wrong ID. Strict cutoff comparisons, ambiguous ties, skipped frame numbers and the ten-candidate limit are worth checking on your own movie. See the [migration guide](https://yonidavidson.github.io/trackpy-rs/guide.html#migration).
