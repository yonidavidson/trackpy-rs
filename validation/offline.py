"""Isolated validation only. Use upstream recursive solver with NumPy neighbors."""
import ast
import sys
import types
from pathlib import Path
import numpy as np

class Neighbors:
    def __init__(self, data, leafsize):
        self.data = np.asarray(data)

    def query(self, points, k, distance_upper_bound):
        dist = np.linalg.norm(points[:, None] - self.data[None, :], axis=-1)
        order = np.argsort(dist, axis=1, kind="stable")[:, :k]
        best = np.take_along_axis(dist, order, axis=1)
        best[best >= distance_upper_bound] = np.inf
        return best, order

def prepare():
    import trackpy
    root = Path(__file__).parent / "reference" / "trackpy"
    assert Path(trackpy.__file__).resolve().parent == root.resolve()
    names = {"guess_pos_columns","default_pos_columns","validate_tuple","is_isotropic","pandas_sort"}
    for path in ("utils", "linking.utils", "linking.subnet", "linking.subnetlinker"):
        file = root.joinpath(*path.split(".")).with_suffix(".py")
        tree = ast.parse(file.read_text())
        if path == "utils":
            tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        else:
            tree.body = [n for n in tree.body if not (isinstance(n, ast.ImportFrom)
                         and n.module in ("scipy.spatial", "scipy"))]
        name = "trackpy." + path
        module = types.ModuleType(name)
        module.__package__ = name.rsplit(".", 1)[0]
        module.np = np
        module.cKDTree = Neighbors
        sys.modules[name] = module
        exec(compile(tree, str(file), "exec"), vars(module))
