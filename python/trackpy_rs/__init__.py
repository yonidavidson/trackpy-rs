"""Link detections into trajectories without modifying the input table."""
import operator
import numpy as np
from ._native import Linker, __version__

__all__ = ["Linker", "link", "link_df", "link_iter", "link_many", "__version__"]

def link_iter(coords_iter, search_range, *, memory=0, link_strategy="lsa"):
    """Yield (frame, ids) for arrays or explicitly numbered (frame, array) pairs."""
    if link_strategy not in ("auto", "lsa"):
        raise ValueError("only linear assignment is supported")
    memory = operator.index(memory)
    if memory < 0:
        raise ValueError("memory must be nonnegative")
    engine = None
    for i, item in enumerate(coords_iter):
        if isinstance(item, tuple) and len(item) == 2 and np.isscalar(item[0]):
            frame, coords = item
        else:
            frame, coords = i, item
        frame = operator.index(frame)
        coords = np.ascontiguousarray(coords, dtype=np.float64)
        if coords.ndim != 2 or coords.shape[1] not in (2, 3):
            raise ValueError("expected N x 2 or N x 3 coordinates")
        if engine is None:
            radii = np.broadcast_to(np.asarray(search_range, dtype=float), (coords.shape[1],))
            engine = Linker(radii.tolist(), memory)
        yield frame, engine.step(frame, coords)

def link(f, search_range, pos_columns=None, t_column="frame", **kwargs):
    """Return a frame-sorted copy with an integer particle column."""
    if pos_columns is None:
        pos_columns = ["z","y","x"] if "z" in f else ["y","x"]
    out = f.copy()
    if out.index.name == t_column:
        out.index.name += "_index"
    out[t_column] = out[t_column].astype(np.int64)
    out.sort_values(t_column, kind="stable", inplace=True)
    times = out[t_column].to_numpy()
    data = np.ascontiguousarray(out[list(pos_columns)], dtype=float)
    starts = np.r_[0, np.flatnonzero(times[1:] != times[:-1])+1, len(times)]
    frames = ((int(times[a]), data[a:b]) for a,b in zip(starts,starts[1:]) if b>a)
    out["particle"] = np.fromiter((p for _, ids in link_iter(frames, search_range, **kwargs)
                                   for p in ids), dtype=np.int64, count=len(times))
    return out

link_df = link

def link_many(movies, search_range, *, workers=2, **kwargs):
    """Link independent movies concurrently, retaining input order and per-movie IDs."""
    from concurrent.futures import ThreadPoolExecutor
    def run(movie):
        return list(link_iter(movie, search_range, **kwargs))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(run, movies))
