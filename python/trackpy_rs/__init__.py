"""Link detections into trajectories without modifying the input table."""
import operator
from collections import namedtuple

import numpy as np
from ._native import Linker, __version__

__all__ = ["Linker", "link", "link_df", "link_iter", "link_many", "__version__"]
_Particle = namedtuple("Particle", "pos t track")
_Track = namedtuple("Track", "id")
_FRAME_ERROR = "frame numbers must be finite integers in the signed 64-bit range"


def _integer(value):
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(_FRAME_ERROR)
    if isinstance(value, (float, np.floating)) and np.isfinite(value) and value.is_integer():
        value = int(value)
    try:
        number = operator.index(value)
    except TypeError:
        raise ValueError(_FRAME_ERROR) from None
    if not -(2**63) <= number < 2**63:
        raise ValueError(_FRAME_ERROR)
    return number


def _times(series):
    values = series.to_numpy()
    if values.dtype.kind == "i":
        return values.astype(np.int64, copy=False)
    if values.dtype.kind == "u":
        if np.any(values >= 2**63):
            raise ValueError(_FRAME_ERROR)
        return values.astype(np.int64)
    if values.dtype.kind == "f":
        # Check before casting. A float representation of INT64_MAX rounds up.
        if not (np.isfinite(values).all() and (values == np.floor(values)).all()
                and (values >= -(2**63)).all() and (values < 2**63).all()):
            raise ValueError(_FRAME_ERROR)
        return values.astype(np.int64)
    return np.fromiter(map(_integer, values), dtype=np.int64, count=len(values))


def _callbacks(engine, tick, frame, times, coords, predictor, dist_func):
    live = engine._sources(tick)
    if not live or not len(coords):
        return {}
    positions = np.array([p for _, _, p in live])
    if predictor is not None:
        particles = [_Particle(pos.copy(), times[t], _Track(i))
                     for (i, t, _), pos in zip(live, positions)]
        predicted = np.ascontiguousarray(list(predictor(frame, particles)), dtype=float)
        if predicted.shape != positions.shape or not np.isfinite(predicted).all():
            raise ValueError("predictor must return one finite position per live particle")
        positions = predicted
    if dist_func is None:
        return {"predicted": positions}
    if len(live) * len(coords) > 8_000_000:
        raise ValueError("custom distance requires at most 8 million source-destination pairs")
    # A general metric has no Euclidean neighborhood bound. Never discard a
    # candidate on grid proximity before the user metric gets to evaluate it.
    distances = np.fromiter((dist_func(a, b) for a in positions for b in coords),
                            dtype=float, count=len(live) * len(coords))
    return {"distances": distances.reshape(len(live), len(coords))}


def link_iter(coords_iter, search_range, *, memory=0, link_strategy="lsa",
              gap_policy="observations", predictor=None, dist_func=None,
              adaptive_stop=None, adaptive_step=0.95):
    """Yield (frame, IDs) for ordered arrays or (frame, array) pairs.

    By default each yielded array counts once toward memory, as in Trackpy.
    Set gap_policy="frames" to age tracks by the difference in frame numbers.
    A predictor(t, particles) returns one position per source. dist_func(a, b)
    returns a nonnegative distance in the units of a scalar search_range.
    adaptive_stop enables local radius reduction for groups over 15 sources.
    """
    if link_strategy not in ("auto", "lsa"):
        raise ValueError("only linear assignment is supported")
    if gap_policy not in ("observations", "frames"):
        raise ValueError("gap_policy must be 'observations' or 'frames'")
    memory = operator.index(memory)
    if not 0 <= memory < 2**64:
        raise ValueError("memory must be a nonnegative 64-bit integer")
    for fn in (predictor, dist_func):
        if fn is not None and not callable(fn):
            raise TypeError("predictor and dist_func must be callable")
    radius = np.asarray(search_range, dtype=float)
    if (radius.ndim > 1 or radius.size not in (1, 2, 3)
            or not np.isfinite(radius).all() or (radius <= 0).any()):
        raise ValueError("expected positive finite search radii")
    if dist_func is not None and radius.size != 1:
        raise ValueError("dist_func requires a scalar search_range")
    adaptive = None
    if adaptive_stop is not None:
        stop, step = float(adaptive_stop), float(adaptive_step)
        if not (0 < stop <= radius.min() and 0 < step < 1):
            raise ValueError("expected 0 < adaptive_stop <= smallest radius and 0 < adaptive_step < 1")
        adaptive = (stop / float(radius.min()), step)
    engine = previous = None
    times = {}
    for i, item in enumerate(coords_iter):
        if isinstance(item, tuple) and len(item) == 2 and np.isscalar(item[0]):
            frame, coords = item
        else:
            frame, coords = i, item
        frame = _integer(frame)
        if previous is not None and frame <= previous:
            raise ValueError("frame numbers must strictly increase")
        previous = frame
        tick = i if gap_policy == "observations" else frame
        coords = np.ascontiguousarray(coords, dtype=np.float64)
        if coords.ndim != 2 or coords.shape[1] not in (2, 3):
            raise ValueError("expected N x 2 or N x 3 coordinates")
        if engine is None:
            radii = np.broadcast_to(radius, (coords.shape[1],))
            engine = Linker(radii.tolist(), memory)
        elif coords.shape[1] != len(radii):
            raise ValueError("coordinate dimension changed")
        kwargs = {}
        if predictor is not None or dist_func is not None:
            if not np.isfinite(coords).all():
                raise ValueError("expected finite coordinates")
            kwargs = _callbacks(engine, tick, frame, times, coords, predictor, dist_func)
            if predictor is not None:
                times[tick] = frame
                while times and next(iter(times)) < tick - memory:
                    del times[next(iter(times))]
        yield frame, engine.step(tick, coords, adaptive=adaptive, **kwargs)


def link(f, search_range, pos_columns=None, t_column="frame", **kwargs):
    """Return a frame-sorted copy. Missing frame numbers consume memory."""
    if pos_columns is None:
        pos_columns = ["z", "y", "x"] if "z" in f else ["y", "x"]
    out = f.copy()
    if out.index.name == t_column:
        out.index.name += "_index"
    out[t_column] = _times(out[t_column])
    out = out.sort_values(t_column, kind="stable")
    times = out[t_column].to_numpy()
    data = np.ascontiguousarray(out[list(pos_columns)], dtype=float)
    if data.shape[1] not in (2, 3):
        raise ValueError("expected two or three position columns")
    starts = np.r_[0, np.flatnonzero(times[1:] != times[:-1]) + 1, len(times)]
    frames = ((int(times[a]), data[a:b]) for a, b in zip(starts, starts[1:]) if b > a)
    kwargs.setdefault("gap_policy", "frames")
    stream = link_iter(frames, search_range, **kwargs)
    out["particle"] = np.fromiter((p for _, ids in stream for p in ids),
                                  dtype=np.int64, count=len(times) or -1)
    return out


link_df = link


def link_many(movies, search_range, *, workers=2, **kwargs):
    """Link independent movies concurrently. Any shared callback must be thread-safe."""
    from concurrent.futures import ThreadPoolExecutor
    def run(movie):
        return list(link_iter(movie, search_range, **kwargs))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(run, movies))
