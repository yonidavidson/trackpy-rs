"""Reproduce the detection table and compare two-frame links on Trackpy test images."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / 'examples' / 'bulk-water.csv'
SOURCE = ('https://raw.githubusercontent.com/soft-matter/trackpy/'
          '15dda52abf8df856331ef525beca5474817db84a/trackpy/tests/video/')
DIGESTS = ('2c5649d57d4868884e647c75b523bf0727789c3fb536b8d5adafc7636af78ad6',
           '7fa00f9e7f2dfc52b1e9ec293739388baf46fbcea43556438b1e8ae6dbfa420e')


def detect(folder=None):
    """Independent preprocessing example. The package itself starts at the table."""
    from scipy.ndimage import gaussian_filter, maximum_filter
    detections = []
    for t, digest in enumerate(DIGESTS):
        name = f'bulk-water_frame{t}.npy'
        if folder:
            data = (Path(folder) / name).read_bytes()
        else:
            with urlopen(SOURCE + name, timeout=30) as response:
                data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'Unexpected content for {name}')
        image = np.load(BytesIO(data), allow_pickle=False).astype(float)
        signal = gaussian_filter(image, 1) - gaussian_filter(image, 6)
        peaks = (signal == maximum_filter(signal, 9)) & (signal > 7)
        for y, x in np.argwhere(peaks):
            if not (3 <= y < image.shape[0]-3 and 3 <= x < image.shape[1]-3):
                continue
            patch = signal[y-3:y+4, x-3:x+4].clip(min=0)
            dy, dx = np.indices(patch.shape)-3
            detections.append((t, x+(dx*patch).sum()/patch.sum(), y+(dy*patch).sum()/patch.sum()))
    return pd.DataFrame(detections, columns=['frame', 'x', 'y']).round(5)


def measure(table, radius):
    import trackpy_rs as tp
    linked = tp.link(table, radius)
    a, b = [part.set_index('particle')[['x','y']] for _, part in linked.groupby('frame')]
    steps = np.linalg.norm((b-a).dropna().to_numpy(), axis=1)
    return len(steps), np.median(steps) if len(steps) else None


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild', action='store_true', help='fetch two pinned frames and rebuild the CSV')
    parser.add_argument('--folder', help='use local copies of the two .npy files with --rebuild')
    args = parser.parse_args()
    if args.rebuild:
        detect(args.folder).to_csv(TABLE, index=False)
    table = pd.read_csv(TABLE)
    print(table.groupby('frame').size())
    for r in (2, 4, 8):
        count, median = measure(table, r)
        print(f'Radius {r} px, {count} links, median step {median:.3f} px')
