"""Reject missing platforms, stray payloads and incomplete release archives."""
from email.parser import BytesParser
from pathlib import Path
import re
import sys
import tarfile
import zipfile

directory = Path(sys.argv[1])
version = sys.argv[2]
assert re.fullmatch(r"\d+\.\d+\.\d+", version)
wheels = list(directory.glob("*.whl"))
sdist = directory / f"trackpy_rs-{version}.tar.gz"
assert len(wheels) == 5 and sdist.is_file(), list(directory.iterdir())
assert set(directory.iterdir()) == {*wheels, sdist}
platforms = set()

def check_metadata(raw):
    meta = BytesParser().parsebytes(raw)
    assert meta["Name"].lower().replace("_", "-") == "trackpy-rs"
    assert meta["Version"] == version
    if version not in ("0.1.0", "0.1.1"):
        assert meta["License-Expression"] == "BSD-3-Clause"
        assert set(meta.get_all("License-File")) == {"LICENSE", "THIRD_PARTY_NOTICE.txt"}
    assert meta["Requires-Python"] == ">=3.10"
    assert {re.split(r"[ ><=]", d)[0] for d in meta.get_all("Requires-Dist")} == {"numpy", "pandas"}
    assert "text/markdown" in meta["Description-Content-Type"]

for wheel in wheels:
    prefix = f"trackpy_rs-{version}-cp310-abi3-"
    assert wheel.name.startswith(prefix), wheel
    tag = wheel.stem[len(prefix):]
    kind = next((k for k in ("manylinux", "macosx", "win") if tag.startswith(k)), None)
    arch = next((a for a in ("x86_64", "aarch64", "arm64", "amd64") if tag.endswith("_"+a)), None)
    platforms.add((kind, arch))
    with zipfile.ZipFile(wheel) as z:
        names = z.namelist()
        assert "trackpy_rs/__init__.py" in names
        assert sum(n.endswith((".so",".pyd")) and n.startswith("trackpy_rs/_native") for n in names) == 1
        assert not any(n.endswith((".pyc", ".mp4", ".onnx")) for n in names)
        assert any(n.endswith("/THIRD_PARTY_NOTICE.txt") for n in names), names
        if version not in ("0.1.0", "0.1.1"):
            assert any(n.endswith("/LICENSE") for n in names)
        check_metadata(z.read(next(n for n in names if n.endswith("/METADATA"))))
    print("Checked", wheel.name)
assert platforms == {("manylinux","x86_64"), ("manylinux","aarch64"), ("macosx","x86_64"),
                     ("macosx","arm64"), ("win","amd64")}, platforms
with tarfile.open(sdist) as src:
    files = {name.partition("/")[2]:name for name in src.getnames()}
    for path in ("Cargo.toml", "Cargo.lock", "build.rs", "src/lib.rs", "src/solver.rs",
                 "src/python.rs", "pyproject.toml", "PYPI.md", "THIRD_PARTY_NOTICE.txt",
                 "python/trackpy_rs/__init__.py"):
        assert path in files, (path, list(files))
    assert not any(p.startswith(("docs/","validation/","target/","tools/film/")) or
                   p.endswith((".so",".pyd",".pyc")) for p in files)
    if version not in ("0.1.0", "0.1.1"):
        assert "LICENSE" in files
    check_metadata(src.extractfile(files["PKG-INFO"]).read())
    print("Checked", sdist.name)
