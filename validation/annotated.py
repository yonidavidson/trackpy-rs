"""Score adjacent-frame links against the annotations of Cimrák et al. (2023).

Data and original labels: https://doi.org/10.3390/data8060106 (CC0).
Provide a directory of downloaded XML files with --data to work offline.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

import numpy as np
import trackpy as tp
import trackpy_rs as rs
from public import check_environment
from trackpy.linking.utils import SubnetOversizeException

REVISION = "fe7eb12cf2ea669f9683622268882b381a7a163c"
FILES = {
    "four_slits": ("cellsFourSlits/fourSlits_annotated_cells_and_tracks_frames_1_150.xml",
                   "035a45c7770ac36f7405b2dff2a39e4cad0d3730f7e891dba9476d1236902c44", 150),
    "u_shape": ("cellsUshapedChannel/uShape_annotated_cells_and_tracks_frames_1_300.xml",
                "d4f3c74566ef87a4cb8d408eeebcddd6471244fb0df5e6324655bfbeeeef445a", 300),
}


def read_frames(name, directory):
    path, expected, length = FILES[name]
    if directory:
        raw = (directory / Path(path).name).read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/icimrak/RBCdataset/{REVISION}/{path}"
        with urllib.request.urlopen(url, timeout=60) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"unexpected content for {path}")
    rng = np.random.default_rng(58)
    frames, labels, excluded = [], [], 0
    for image in ET.fromstring(raw).findall("./images/image"):
        boxes = image.findall("boundingboxes/boundingbox")
        ids = [int(b.findtext("class_name/track_id")) for b in boxes]
        counts = Counter(ids)
        # A repeated ID within one frame cannot be an unambiguous endpoint.
        keep = rng.permutation([i for i, label in enumerate(ids) if counts[label] == 1])
        excluded += len(ids) - len(keep)
        labels.append([ids[i] for i in keep])
        def center(box):
            return [float(box.findtext(a)) + float(box.findtext(b)) / 2
                    for a, b in (("y_left_top", "height"), ("x_left_top", "width"))]
        frames.append(np.asarray([center(boxes[i]) for i in keep]).reshape(-1, 2))
    assert len(frames) == length
    return frames, labels, excluded


def score(result, labels):
    prev = {}
    correct = predicted = truth = 0
    for t, ((frame, ids), actual) in enumerate(zip(result, labels, strict=True)):
        assert frame == t and len(ids) == len(actual) == len(set(ids))
        now = dict(zip(ids, actual))
        common = prev.keys() & now.keys()
        correct += sum(prev[i] == now[i] for i in common)
        predicted += len(common)
        truth += len(set(prev.values()) & set(now.values()))
        prev = now
    return dict(correct=correct, wrong=predicted-correct, missed=truth-correct,
                precision=correct/predicted, recall=correct/truth,
                f1=2*correct/(predicted+truth))


def evaluate(name, directory):
    frames, labels, excluded = read_frames(name, directory)
    runs = []
    settings = [(r, None) for r in (4, 8, 12, 16)]
    if name == "four_slits":
        settings.extend((r, None) for r in (24, 32, 40, 48, 64))
        # Exploratory estimate using the first ten frames, without track IDs.
        delta = np.vstack([(b[:,None,:] - a[None,:,:]).reshape(-1, 2)
                           for a,b in zip(frames[:9], frames[1:10])])
        bins = Counter(map(tuple, np.rint(delta / 5).astype(int)))
        drift = np.array(bins.most_common(1)[0][0]) * 5
        settings.extend((r, drift) for r in (16, 32, 48))
    for radius, velocity in settings:
        def predict(t, particles):
            return [p.pos + (t-p.t) * velocity for p in particles]
        options = {} if velocity is None else {"predictor": predict}
        scores = {}
        for engine in (tp, rs):
            try:
                links = engine.link_iter(frames, radius, memory=0, **options)
                scores[engine.__name__] = score(links, labels)
            except SubnetOversizeException as exc:
                scores[engine.__name__] = {"error": str(exc)}
        runs.append(dict(radius_px=radius, drift_yx=None if velocity is None
                         else velocity.tolist(), **scores))
    return dict(sequence=name, frames=len(frames), detections=sum(map(len, frames)),
                excluded=excluded, tracks=len(set().union(*labels)), runs=runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    check_environment()
    print(json.dumps(dict(revision=REVISION, trackpy=tp.__version__,
                          trackpy_rs=rs.__version__, memory=0, seed=58,
                          results=[evaluate(name, args.data) for name in FILES]), indent=2))
