# Trackpy-RS

How freely can a bead move inside a gel? How fast can a microscopic robot swim? A microscope records a series of positions. Trackpy-RS links those positions across frames so you can measure motion in Python.

[Run the experiment](https://yonidavidson.github.io/trackpy-rs/#explore) · [Watch the 2:16 film](https://yonidavidson.github.io/trackpy-rs/trackpy-rs.mp4) · [User guide](https://yonidavidson.github.io/trackpy-rs/guide.html) · [Notebook](examples/first-tracks.ipynb) · [Validation](validation/REPORT.md)

[![What can a bead tell us? A narrated film about measuring motion](docs/poster.jpg)](https://yonidavidson.github.io/trackpy-rs/#film)

Trackpy-RS is an independent, AI-assisted Rust port of Trackpy’s particle linking stage. Start with detected positions in a Python table or a stream of frames. Rust assigns one ID per observation, so you can measure displacement or group detections into trajectories. Keep using your existing detector for image processing and feature refinement.

## Install from PyPI

Use standard CPython 3.10 or newer. [Trackpy-RS on PyPI](https://pypi.org/project/trackpy-rs/) provides wheels for Linux with glibc on x86-64 and ARM64, macOS on Intel and Apple silicon, and Windows on x86-64.

```sh
python -m pip install --upgrade trackpy-rs
python -c "import trackpy_rs as tp; print(tp.__version__)"
```

Install `trackpy-rs` with a hyphen and import `trackpy_rs` with an underscore. [GitHub releases](https://github.com/yonidavidson/trackpy-rs/releases) include the same files and their SHA-256 checksums. The sample data and notebook live in the [examples folder](examples/). [Wheel checks and release process](releases/README.md)

## Upgrading to 0.1.1

- Points exactly on the radius are eligible. Fractional frames and invalid times raise an error before any conversion.
- Numbered `link_iter` and `link_many` streams now count supplied arrays like Trackpy 0.7. For 0.1.0 behavior set `gap_policy="frames"`. Tables and direct `Linker.step` calls still count skipped numbers. Empty frames count in either mode.
- Use a `predictor` for drift, `dist_func` for a custom metric, or `adaptive_stop` and `adaptive_step` for local radius reduction. See [runnable examples](https://yonidavidson.github.io/trackpy-rs/guide.html#motion). Python metrics compare each pair and have a separate performance cost.

This is an alpha release. Check a representative movie before changing a research pipeline. Ties and crowded scenes can yield different IDs.

## What researchers measure

Three studies used the original [Trackpy](https://github.com/soft-matter/trackpy). This Rust port implements the step that connects positions into tracks.

| Research question | What the tracks reveal |
| --- | --- |
| [How do beads move inside a gel?](https://doi.org/10.1039/C6SM01395C) | Rodell et al. compared bead motion in gel and in its pores using mean squared displacement. |
| [Does protein mobility depend on cluster size?](https://doi.org/10.1038/s41592-021-01261-w) | Foley et al. tracked protein complexes on a membrane, allowing gaps of three frames. |
| [How fast does a microrobot swim?](https://doi.org/10.1002/smll.202505946) | Raj et al. used the slopes of position over time to measure the velocity of spinning helices. |

A different search radius can change a result. In the [two-frame water example](https://yonidavidson.github.io/trackpy-rs/#measurement), allowing five more pairs raises mean squared displacement by 25%. Fast linking makes it easier to repeat the analysis with several settings. Check the extra matches against the images before drawing conclusions.

## Try it from source

With Git, CPython and stable Rust, run `python -m pip install .` from the repository root to build a Python package. For local development and validation on Linux or macOS, use the following checkout workflow with Python 3.12. The helper runs offline after you fetch the locked dependencies.

```sh
git clone https://github.com/yonidavidson/trackpy-rs.git
cd trackpy-rs
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy pandas
cargo fetch --locked
sh tools/build.sh
export PYTHONPATH="$PWD/python"
python examples/quickstart.py
```

## Bridge one missing frame

```python
import pandas as pd
import trackpy_rs as tp

points = pd.DataFrame({
    "frame": [0, 1, 3],
    "x": [1.0, 1.3, 1.6],
    "y": [0.0, 0.0, 0.0],
})
for m in (0, 1):
    tracks = tp.link(points, search_range=1.0, memory=m)
    print(tracks.particle.tolist())
# [0, 0, 1]
# [0, 0, 0]
```

Frame 2 is missing. With memory 1, the previous observation remains eligible when frame 3 arrives. The search radius still applies to displacement from the last observed position. The linker leaves the missing frame empty.

Use `link_iter` to stream arrays and `link_many` to run independent movies concurrently. The Rust API starts with `Linker::new(&[radius_y, radius_x], memory)` followed by `step(frame, flat_coordinates)`. [See 3D examples and migration limits](https://yonidavidson.github.io/trackpy-rs/guide.html#api).

## What changes on microscope images?

Run `python examples/water.py` on [925 detections](examples/bulk-water.csv) from two of Trackpy’s bulk-water frames. Raising the search radius from 2 to 4 pixels yields 447 linked pairs instead of 442. Increasing it to 8 adds none. Extra matches can be wrong, so inspect the images when choosing a radius. [Recreate the detections](https://yonidavidson.github.io/trackpy-rs/guide.html#water).

## Did we recover the annotated tracks?

We removed identities and shuffled detections from two [independently annotated videos](https://doi.org/10.3390/data8060106). A 16-pixel search recovered 14,853 of 14,912 consecutive pairs in a U-shaped channel. In a faster slit channel the same setting recovered only 909 of 5,460. Estimating drift from the first ten frames raised that to 5,197, with 27 wrong links. These are exploratory linking results on supplied detections. [Compare settings interactively](https://yonidavidson.github.io/trackpy-rs/#labels) · [All errors and raw data sources](validation/REPORT.md)

## What got faster?

For the standard [PyPI Trackpy 0.7](https://pypi.org/project/trackpy/0.7/) install without optional Numba, we left both Python linking strategies at their defaults. Trackpy-RS 0.1.1 produced the same trajectories after relabeling.

| Synthetic movie | Detections | Trackpy 0.7 | Trackpy-RS | Speedup |
|---|---:|---:|---:|---:|
| 2D | 90,007 | 706.77 ms | 48.78 ms | 14.5× |
| 3D | 89,940 | 689.47 ms | 83.74 ms | 8.2× |

These are seven-run medians on one Linux x86-64 machine. [Raw timings](validation/public.json) · [Optional Numba comparison](validation/public-numba.json) · [Reproduction and limits](validation/REPORT.md)

### Earlier film benchmark

The film used a separate run against a pinned development snapshot with SciPy linear assignment.

On one Linux x86-64 runner the two Python streaming APIs grouped every detection into the same trajectories after ID normalization.

| Synthetic movie | Detections | Trackpy with SciPy LSA | Trackpy-RS | Speedup |
|---|---:|---:|---:|---:|
| 2D | 90,007 | 980.19 ms | 36.49 ms | 26.9× |
| 3D | 89,940 | 1,009.71 ms | 62.84 ms | 16.1× |

Medians of seven timed runs over 100 frames. Timing includes iteration, linking and collection. It excludes image processing, input generation and correctness checks. Results depend on density, hardware and parameters. [Raw samples](validation/paired.json) · [Methods](validation/REPORT.md) · [Original run](https://github.com/yonidavidson/trackpy-rs/actions/runs/49913706548)

## Reproduce the experiment

- Run `sh tools/check.sh` for Rust and Python tests, the offline reference comparison and a standalone benchmark. See the [report](validation/REPORT.md) for the paired test.
- Run `python examples/flow.py` to regenerate the simulated detections and the native reference IDs. The site passes only x and y to the Rust linker compiled to WebAssembly. Every parameter change reruns all 180 frames locally.
- Run `rustup target add wasm32-unknown-unknown`, then `sh tools/web.sh` and `node tests/site.js` to rebuild and compare browser results against the native fixture.
- Serve `docs/` with `python -m http.server 8000 --directory docs`. All assets are local. [Rebuild the film, captions and score](tools/film/README.md).

## Provenance

The reference subset in validation/reference comes from [soft-matter/trackpy](https://github.com/soft-matter/trackpy/tree/15dda52abf8df856331ef525beca5474817db84a) and retains its [BSD license](validation/reference/LICENSE). The two empty package initializers isolate the linking modules. The offline loader changes imports in memory only. See also Crocker and Grier, [Methods of Digital Video Microscopy for Colloidal Studies](https://doi.org/10.1006/jcis.1996.0217). This project is independent of upstream Trackpy.

The [microscopy table](examples/bulk-water.csv) derives from the same upstream [test video files](https://github.com/soft-matter/trackpy/tree/15dda52abf8df856331ef525beca5474817db84a/trackpy/tests/video). DM Sans, DM Mono and Fraunces are bundled with their [SIL Open Font Licenses](docs/fonts).

## License

The original Trackpy-RS implementation is available under the [BSD 3-Clause License](LICENSE). The [upstream Trackpy notice](THIRD_PARTY_NOTICE.txt) remains in effect for upstream material. Bundled fonts, data and reference code retain their respective terms.
