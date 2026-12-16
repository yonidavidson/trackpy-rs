#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. .venv/bin/activate
export PYTHONNOUSERSITE=1 PYTHONPATH="$PWD/python:$PWD/validation/reference" CARGO_NET_OFFLINE=true
sh tools/build.sh
cargo test --locked --release
python -m unittest discover -s tests -v
python validation/compare.py --offline
python validation/bench.py
