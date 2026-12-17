#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PYO3_PYTHON="$(command -v python3)"
cargo build --offline --locked --features python --release
case "$(uname)" in
 Darwin) ext=dylib ;;
 Linux) ext=so ;;
 *) echo "Use a Unix build host" >&2; exit 1 ;;
esac
tmp="python/trackpy_rs/_native.so.$$"
cp "target/release/libtrackpy_rs.$ext" "$tmp"
mv -f "$tmp" python/trackpy_rs/_native.so
