# The missing particle

[Watch the 80-second film](https://yonidavidson.github.io/trackpy-rs/trackpy-rs.mp4) · [Transcript](narration.txt) · [English captions](trackpy-rs.vtt)

The opening and closing streamlines are an illustration. The simulation, dropout close-up and timings use the same checked-in data as the website. The middle diagrams explain a search radius and the competing assignment from `tests/test_api.py`. The plot of frames 73 through 83 shows vertical position against time. The dashed segment joins real detections without adding values in the gap.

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

The narration uses Kokoro-ONNX, af_heart, US English and speed 1.03. Each paragraph starts 320 ms into an eight-second scene. “Track pie” is a pronunciation hint for Trackpy. The synthesizer writes a 24 kHz mono stem. The stereo score is synthesized in [score.py](score.py). The mix uses FFmpeg loudness normalization before AAC encoding. The published render measured −16.3 LUFS integrated and −2.0 dB true peak. Models stay out of Git.

The verifier decodes all 1,920 frames, checks stereo level and duration, and compares embedded and web captions with the cue sheet. A fresh voice render may vary across platforms. If timings change, inspect `.film/cues.json` and `.film/voice.vtt`, then update the checked-in cues, both VTT copies and the MP4 together. Check the scene transitions, particularly at 32 and 40 seconds. The site offers an optional local device voice when available and mutes the film while it is active.
