# Local validation report

## Scope and environment

macOS arm64, Rust 1.99.0 release, Python 3.14.8 in .venv, NumPy 2.3.4 and pandas 2.3.3. No package installation succeeded during the run. The available Python environment reuses installed site packages. No cloud run or deployment was performed.

## Correctness

- One Rust test checks 2,000 small rectangular assignment matrices against exhaustive enumeration of assignments. Entries are multiples of 1/16. This tests optimal cost independently of the upstream code.
- Seven Python unit tests cover the missing-link penalty, memory across integer frame gaps, empty frames, axis scaling, invalid inputs, ties and cutoff behavior, and parallel execution of independent movies.
- For each dimension, seeds 0 through 49 generate 20 frames of 40 moving points before random omissions. Memory cycles through zero, one and two. Odd seeds use per-axis radii. Both implementations receive the same shuffled detections. Each frame must have unique IDs. IDs are normalized in order of first appearance before comparing every detection. All 100 sequences matched.
- The offline comparator uses upstream Trackpy's recursive solver and subnet and memory code. It loads selected utility functions and substitutes an exhaustive NumPy neighbor query for SciPy cKDTree. No timing comparison uses this adapter. Native SciPy linear assignment and Numba hybrid comparison remain untested. Once the requirements are available, run `PYTHONPATH=python:validation/reference .venv/bin/python validation/compare.py` and inspect the strategy printed for each run.
- These tests use synthetic inputs. They do not establish accuracy on microscope data, exact tie equivalence or full API compatibility. Memory may link unrelated nearby detections. The search keeps ten nearest candidates and uses a strict cutoff.

## Timing

One untimed warmup and seven timed calls per dimension. Seed 58, 1,000 simulated points, 100 frames, 10% random omissions, standard deviation 0.16 per step, radius 1 and memory 2. Each call includes Python iteration, native linking and collecting output. Generation and verification are outside the timed section. Each timed output equaled the warmup output.

| Dimensions | Detections | Median | Detections/s |
|---|---:|---:|---:|
| 2D | 90,007 | 32.04 ms | 2,808,871 |
| 3D | 89,940 | 55.48 ms | 1,621,048 |

[All samples](results.json). No upstream speedup or peak memory claim is made.

## Demo and release checks

The site replays 180 frames of a separate simulation with 60 known identities. The three dropouts last three, two and five frames respectively. Memory 0, 2 and 5 produce 63, 62 and 60 tracks. With memory 5, every true identity keeps one inferred ID. Data regeneration, notebook code and relative asset links passed. Node tests use mock DOM, canvas and speech objects for 540 frame states, three gap replays and four cue events. They do not establish browser rendering or audible speech.

FFmpeg decoded all 864 frames. The current 36-second 1280 × 720 H.264 file contains AAC audio narration. Optional Web Speech playback is unverified. Headless preview and browser file access were unavailable. The narrated MP4 was listened to and cue timing checked. The narration uses Kokoro-ONNX with the af_heart voice.
