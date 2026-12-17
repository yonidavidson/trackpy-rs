"""Run from a plain interpreter after installing a built distribution."""
from importlib import metadata
from pathlib import Path
import platform
import re
import sys

import trackpy_rs as tp
from trackpy_rs import _native

root = Path(__file__).resolve().parents[1]
dist = metadata.distribution('trackpy-rs')
assert dist.version == tp.__version__ == _native.__version__
assert Path(tp.__file__).resolve() == Path(dist.locate_file("trackpy_rs/__init__.py")).resolve()
assert not Path(_native.__file__).resolve().is_relative_to(root / 'python')
assert tp.link_df is tp.link
assert all(hasattr(tp, name) for name in tp.__all__)
examples = re.findall(r"```python\n(.*?)```", (root / "PYPI.md").read_text(encoding="utf-8"), re.S)
assert len(examples) == 2
for example in examples:
    exec(example, {})
print(f"Installed {dist.name} {dist.version} on {platform.platform()}, CPython {sys.version}")
