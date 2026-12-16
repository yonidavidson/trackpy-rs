# Trackpy-RS

Link 2D and 3D detections across frames using Rust and Python. This preview implements the particle linking stage of Trackpy. Input is a table or sequence of positions. Image detection and feature refinement are outside its scope.

[Interactive demo source](docs/index.html) · [36-second film](docs/trackpy-rs.mp4) · [Guide](docs/guide.html) · [Notebook](examples/first-tracks.ipynb) · [Validation](validation/REPORT.md)

![Trajectories of 60 simulated particles](docs/poster.png)

## Use the local build

From the repository root, use a dedicated Python environment with NumPy and pandas. The offline helper expects Cargo, a Rust compiler and cached dependencies matching Cargo.lock. The current environment was created with system site packages enabled to reuse NumPy and pandas. There is no published wheel.

```sh
source .venv/bin/activate
sh tools/build.sh
export PYTHONPATH="$PWD/python"
python examples/quickstart.py
```

```python
import pandas as pd
import trackpy_rs as tp

points = pd.DataFrame({"frame":[0,1,3], "x":[1.,1.3,1.6], "y":[0.,0.,0.]})
assert tp.link(points, 1., memory=1).particle.tolist() == [0,0,0]
assert tp.link(points, 1., memory=0).particle.tolist() == [0,0,1]
```

The native API is Linker::new(&[radius_y, radius_x], memory) followed by step(frame, flat_coordinates). For 3D, supply three radii in coordinate order. Each step returns IDs in input order. Only the most recent observation of each live track is retained.

## Reproduce

Run `sh tools/check.sh` for the release build, solver checks, Python API tests, offline validation and fresh timings. The benchmark prints fresh results without changing the recorded baseline. Run `python tests/artifacts.py` and `node tests/site.js` for the demo and documentation checks. See the [report](validation/REPORT.md) for prerequisites and methodology.

## Demo and site

Run `python examples/flow.py` to regenerate the trajectories. The known simulation identities verify the example and select the highlighted point. All track colors and totals use the inferred IDs. The playback data is precomputed.

`python examples/film.py` renders the silent base film and poster using Pillow and FFmpeg with libx264. It replaces the existing MP4 with a silent base film. The included MP4 has English narration generated with Kokoro-ONNX (af_heart); the web player also offers optional on-device speech. No speech model or voice file is bundled. See [narration sources and reproduction](tools/film/README.md).

The static site uses relative paths and docs/.nojekyll. Its intended GitHub Pages source is main, /docs. It works without an external CDN.

## Provenance

The reference subset in validation/reference comes from [soft-matter/trackpy](https://github.com/soft-matter/trackpy/tree/15dda52abf8df856331ef525beca5474817db84a) and retains its [BSD license](validation/reference/LICENSE). The two empty package initializers isolate the linking modules. The offline loader changes imports in memory only. See also Crocker and Grier, [Methods of Digital Video Microscopy for Colloidal Studies](https://doi.org/10.1006/jcis.1996.0217). This project is independent of upstream Trackpy.
