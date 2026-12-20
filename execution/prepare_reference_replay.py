"""Derive portable paired observations from original full precision bands and lossless class previews."""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

from preserve_research import ARCHIVE, ROOT, verify
from score_reference_maps import ASSETS, KEEP_SCL, check_bands, crop_map, crop_classes

USED = {'mepsi': '03 04 05 08', 'tfidi': '03 08 11', 'hsai': '02 04 08 11',
        'pcadi': '02 03 04 08', 'cctti': '02 04 08 11'}


def decode(rgb: np.ndarray, preview: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Invert the exact preview() tint, rejecting ambiguous, resized or edited pixels."""
    if preview.shape != rgb.shape or preview.dtype != np.uint8:
        raise ValueError('Expected full-size RGB8 preview')

    def matches(color: np.ndarray) -> np.ndarray:
        return np.all((color * 255).astype('uint8') == preview, axis=-1)

    untouched = matches(rgb)
    target = matches((rgb * 0.4 + np.array([0, 1, 1]) * 0.6).astype(rgb.dtype))
    background = matches((rgb * 0.75 + np.array([1, 0, 1]) * 0.25).astype(rgb.dtype))
    count = untouched.astype('uint8') + target + background
    if (count != 1).any():
        raise ValueError(f'{(count == 0).sum()} unmatched or {(count > 1).sum()} ambiguous pixels')
    return target, background


def prepare() -> None:
    if verify(ARCHIVE, ARCHIVE / 'SHA256SUMS') != 54:
        raise ValueError('Incomplete snapshot')
    folder = ROOT / 'evidence/replay'
    for name in ('masks', 'bands'):
        (folder / name).mkdir(parents=True, exist_ok=True)
    docs = ROOT / 'docs/evidence'
    scenes = json.loads((docs / 'reference-scenes.json').read_text())['scenes']
    with (docs / 'reference-maps.csv').open() as stream:
        rows = {(r['record'].lower(), r['site']): r for r in csv.DictReader(stream)}
    for name, scene in scenes.items():
        key = name.rsplit('-', 1)[0]
        base = key.split('-')[0]
        row = rows[key, scene['site']]
        with np.load(ARCHIVE / f'{name}.npz') as arrays:
            if arrays['used'].tolist() != scene['ids']:
                raise ValueError(f'{name}: different satellite tiles')
            b = {k: arrays[k] for k in ASSETS}
        check_bands(scene, b, scene['ids'])
        rgb = np.clip(np.stack([b['B04'], b['B03'], b['B02']], -1) * 3.5, 0, 1)
        with Image.open(ARCHIVE / f'{name}-classes.png') as im:
            target, background = decode(rgb, np.asarray(im))
        valid = np.isin(b['SCL'], KEEP_SCL) & np.all([v > 0 for k, v in b.items() if k != 'SCL'], axis=0)
        keep = target | background
        if np.any(keep & ~valid) or (target.sum(), background.sum()) != (int(row['target_px']), int(row['background_px'])):
            raise ValueError(f'{name}: original class mismatch')
        if base == 'cctti':
            cdl = crop_map(scene['crs'], tuple(scene['bounds']), 2022, ARCHIVE)
            rebuilt = crop_classes(cdl, valid, 3)
            if not np.array_equal(target, rebuilt[0]) or not np.array_equal(background, rebuilt[1]):
                raise ValueError(f'{name}: crop map differs from archived classes')
        np.savez_compressed(folder / 'masks' / f'{name}.npz', target=target, background=background)
        if row['auc_ours']:
            bands = {}
            for band in USED[base].split():
                k = 'B' + band
                values = b[k][keep]
                packed = np.rint(values * 10000).astype('<u2')
                if not np.array_equal(packed.astype('float32') / 10000, values):
                    raise ValueError(f'{name}: loss converting {k}')
                bands[k] = packed
            np.savez_compressed(folder / 'bands' / f'{name}.npz', **bands)
        print(name, target.sum(), background.sum(), flush=True)


if __name__ == '__main__':
    prepare()
