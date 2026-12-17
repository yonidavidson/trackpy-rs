"""Regenerate the website and film data with python examples/steps.py."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import trackpy_rs as tp

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "docs/steps.js"


def compare():
    data = pd.read_csv(ROOT / "examples/bulk-water.csv")
    runs = []
    previous = set()
    for radius in (2, 4):
        linked = tp.link(data, search_range=radius)
        xy = linked.pivot(index="particle", columns="frame", values=["x","y"]).dropna()
        # Check the actual endpoint pairs. A larger radius can also reassign links.
        pairs = set(map(tuple, xy.to_numpy()))
        assert previous <= pairs
        previous = pairs
        step = np.hypot(xy.x[1] - xy.x[0], xy.y[1] - xy.y[0])
        runs.append(dict(radius=radius, count=len(step), median=round(step.median(), 6),
                         msd=round((step**2).mean(), 8),
                         bins=np.histogram(step, bins=np.arange(41) / 10)[0].tolist()))
    assert runs[0]["bins"][:20] == runs[1]["bins"][:20]
    return runs


if __name__ == "__main__":
    runs = compare()
    print(runs)
    DEST.write_text("const WATER=" + json.dumps(runs, separators=(",", ":")) + ";\n")
