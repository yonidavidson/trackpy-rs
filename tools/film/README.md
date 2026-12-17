# What can a bead tell us?

[Watch the 2:16 film](https://yonidavidson.github.io/trackpy-rs/trackpy-rs.mp4) · [Transcript](narration.txt) · [English captions](trackpy-rs.vtt)

## Evidence behind the film

- **0:00 / Research.** The opening streamlines, walks in pores, protein clusters and spinning helix are original illustrations. The three studies used the original Trackpy. [Rodell et al. (2016), Fig. 7](https://doi.org/10.1039/C6SM01395C) compared bead motion in a hydrogel and its pores. [Foley et al. (2021)](https://doi.org/10.1038/s41592-021-01261-w) tracked membrane proteins with a three-frame memory. [Raj et al. (2025)](https://doi.org/10.1002/smll.202505946) fitted position over time to measure microrobot velocity.
- **0:32 / Simulation.** The 60 beads and gap close-up use the same checked-in movie as the website. The dashed segment on the plot of vertical position against time connects two endpoints. No observation exists in frames 77 to 79. Displacement uses both x and y.
- **1:20 / Assignment.** The radius diagram is illustrative. The competing assignment uses the coordinates in `tests/test_api.py`.
- **1:36 / Measurement.** The histogram shows two runs of Trackpy-RS on 925 detections from [Trackpy’s bulk-water frames](https://github.com/soft-matter/trackpy/tree/15dda52abf8df856331ef525beca5474817db84a/trackpy/tests/video). The axis bins are 0.1 px wide. All 442 original pairs remain when the radius increases. The five extra pairs increase mean squared displacement by about 25%. The schematic squares show why longer steps carry more weight.
- **2:00 / Performance.** The time comparison comes from the separate 2D synthetic [benchmark](../../validation/REPORT.md). The final illustration links back to the site.

The film reads the saved histogram in `docs/steps.js`. To recompute it with the released package, install `trackpy-rs` and run `python examples/steps.py` from the root. The website and film share this file.

## Rebuild the picture and sound

Run from the repository root with Linux x86-64, Python 3.12, FFmpeg with libx264, FFprobe and curl. The commands write new masters under `.film/` and leave the published MP4 alone. Use a clean work directory or a new output name for subsequent renders.

```sh
python3.12 -m venv .venv-film
. .venv-film/bin/activate
python -m pip install -r tools/film/requirements.txt pillow==13.0.0 fonttools==4.69.1
mkdir -p .film
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  curl -fL "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f" -o ".film/$f"
done
sha256sum -c tools/film/models.sha256
python tools/film/voice.py
python tools/film/score.py
python examples/film.py --proof
python examples/film.py
sh tools/film/mux.sh
python tools/film/verify.py .film/trackpy-rs-narrated.mp4
```

The title animation follows 34 projected curves from [field.py](field.py). Run `python tools/film/field.py` to regenerate the poster background and paths in `docs/`. The normal render uses the checked-in image, paths and OFL webfonts. The optional `sh tools/film/assets.sh` refreshes fonts from Fontsource using npm in a clean work directory.

## Timing and checks

The narration uses Kokoro-ONNX, af_heart, US English and speed 1.03. Each paragraph starts 320 ms into an eight-second scene. “Track pie” is a pronunciation hint for Trackpy. The synthesizer writes a 24 kHz mono stem. The stereo score is synthesized in [score.py](score.py). The mix uses FFmpeg loudness normalization before AAC encoding. The published render measured −16.2 LUFS integrated and −2.0 dB true peak. Models stay out of Git.

The verifier decodes all 3,264 frames, checks stereo level and duration, and compares embedded and web captions with the cue sheet. A fresh voice render may vary across platforms. If timings change, inspect `.film/cues.json` and `.film/voice.vtt`, then update the checked-in cues, both VTT copies and the MP4 together. Check the scene transitions, particularly at 56 and 64 seconds. The site offers an optional local device voice when available and mutes the film while it is active.
