# Particle linking validation

## Trackpy-RS 0.1.1 and PyPI Trackpy 0.7

Both installed Trackpy 0.7 and the local 0.1.1 release build produced identical trajectory membership on the two synthetic benchmark movies after ID normalization. The standard comparison passes only the arrays, radius and memory, leaving each library to pick its default strategy. The optional Numba run is a separate process with the same workload and a warmup before timing.

| Trackpy installation | Movie | Trackpy | Trackpy-RS | Ratio |
|---|---|---:|---:|---:|
| PyPI default | 2D | 706.77 ms | 48.78 ms | 14.5× |
| PyPI default | 3D | 689.47 ms | 83.74 ms | 8.2× |
| With Numba 0.63.1 | 2D | 1,120.57 ms | 54.28 ms | 20.6× |
| With Numba 0.63.1 | 3D | 897.07 ms | 80.99 ms | 11.1× |

[Standard samples](public.json) · [Numba samples](public-numba.json) · [Timing and equivalence checks](public.py)

The machine ran Linux x86-64, Rust 1.100.1, CPython 3.12.16, NumPy 2.3.5, pandas 2.2.3 and SciPy 1.17.0. Each ratio compares medians of seven alternating runs within the same process. The 2D and 3D movies contain 90,007 and 89,940 detections respectively. Generation, assignment checks and input parameters follow the same method as the earlier experiment below. These figures cover native Euclidean linking. Python callbacks, detection and all image processing lie outside these timings. Relative speed depends on ambiguous groups and hardware.

The public comparison also checks 100 smaller seeded movies, three bulk-water radii, exact and nearby cutoffs, numbered streams with and without an explicit blank frame, prediction and local adaptive search. These passing examples leave room for other inputs to differ.

## Independently labelled microscopy

[Cimrák, Tarábek and Kajánek (2023)](https://doi.org/10.3390/data8060106) published partially annotated videos of red blood cells flowing through microfluidic devices. [Pinned CC0 dataset](https://github.com/icimrak/RBCdataset/tree/fe7eb12cf2ea669f9683622268882b381a7a163c) · [Scoring code](annotated.py) · [All settings and both engines](annotated.json)

We took the center of each annotated box, discarded all four boxes involved in two duplicate frame/ID combinations in the U-channel, and shuffled detections within each frame with seed 58. The linkers received only coordinates. The 150-frame slit video has 5,730 retained detections from 268 labels. The 300-frame U-channel has 15,133 from 84. We used zero memory. Each eligible pair is the same annotated identity in two consecutive frames. A wrong association can also cause a missed true link.

| Channel | Radius | Predicted step in x | Correct | Wrong | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| U | 16 px | 0 | 14,853 | 55 | 59 | 99.63% | 99.60% |
| Slits | 16 px | 0 | 909 | 486 | 4,551 | 65.16% | 16.65% |
| Slits | 16 px | 20 px | 5,197 | 27 | 263 | 99.48% | 95.18% |
| Slits | 32 px | 0 | 4,391 | 672 | 1,069 | 86.73% | 80.42% |
| Slits | 32 px | 20 px | 5,459 | 1 | 1 | 99.98% | 99.98% |

Precision divides correct links by proposed links. Recall divides correct links by annotated pairs. The table shows Trackpy-RS. At 16 pixels in the U-channel, Trackpy 0.7 found 14,852 or 14,853 correct pairs across repeated runs. Equally good assignments can vary. Both engines showed the same large effect of drift in the slit example. At 64 pixels the default upstream solver stopped on a component with 32 sources. The raw results record this failure.

We extended the slit radius sweep after seeing poor recall at 16 pixels. To estimate drift, we binned every pairwise displacement between consecutive frames in the first ten slit frames into 5-pixel bins. The modal bin was (y=0, x=20). This estimate used no identity labels. It was scored on the same movie, including those ten frames. These are exploratory parameter comparisons with partial annotations. They do not validate image detection, complete track continuity or generalization to new movies.

### Reproduce with the PyPI reference

After building the extension, use a clean Python 3.12 environment with the following settings. The first two scripts check the imported Trackpy path. The XML files are downloaded and verified against SHA-256 digests. For offline scoring, provide both original XML files in a directory via `--data DIRECTORY`.

```sh
export PYTHONPATH="$PWD/python"
python -m pip install trackpy==0.7 numpy==2.3.5 pandas==2.2.3 scipy==1.17.0
python validation/public.py
python validation/annotated.py
python -m pip install numba==0.63.1 llvmlite==0.46.0
python validation/public.py
```

## Earlier paired comparison used in the film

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
- Seventeen Python unit tests cover the missing-link penalty, memory across integer frame gaps, empty frames, axis scaling, invalid inputs, ties, prediction, periodic distances, local adaptive search, cutoff behavior and parallel execution of independent movies.
- For each dimension, seeds 0 through 49 generate 20 frames of 40 moving points before random omissions. Memory cycles through zero, one and two. Odd seeds use per-axis radii. Both implementations receive the same shuffled detections. Each frame must have unique IDs. IDs are normalized in order of first appearance before comparing every detection. All 100 sequences matched.
- The offline comparator uses upstream Trackpy's recursive solver and subnet and memory code. It loads selected utility functions and substitutes an exhaustive NumPy neighbor query for SciPy cKDTree. No timing comparison uses this adapter.
- The two-frame [microscopy example](../examples/water.py) measures links at radii 2, 4 and 8 pixels. The detector is independent of the package. The example compares trajectory membership to the reference with SciPy. There are no ground-truth identities for these frames.
- The interactive experiment shuffles 60 known identities over 180 frames and removes ten observations. At radius 0.060, memory 0, 2 and 5 yield 63, 62 and 60 IDs. The browser test compares every WebAssembly assignment with native output at those settings. The selected three-frame gap also reconnects at memory 3. IDs in the export come from the active run.

## Limits

Agreement with a reference cannot establish physical accuracy. A nearby particle can claim the wrong ID. Near-boundary distances, ambiguous ties, skipped frame numbers and the ten-candidate limit are worth checking on your own movie. See the [migration guide](https://yonidavidson.github.io/trackpy-rs/guide.html#migration).
