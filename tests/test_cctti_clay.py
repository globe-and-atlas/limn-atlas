"""CCTTI secondary soil diagnostic. These tests require no remote data access."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
import cctti_clay as clay


class ClayTests(unittest.TestCase):
    def test_mass_conversion_and_coverage_boundary(self):
        data = np.array([0, 245, clay.NODATA, clay.NODATA])
        self.assertEqual(clay.summarize(data), dict(clay_pct=12.25, coverage=.5))
        data[0] = clay.NODATA
        self.assertEqual(clay.summarize(data), dict(clay_pct=None, coverage=.25))
        data[1] = clay.NODATA
        self.assertEqual(clay.summarize(data), dict(clay_pct=None, coverage=0))
        for bad in [-1, 1001]:
            with self.assertRaises(ValueError):
                clay.summarize(np.array([bad]))

    def test_grid_samples_utm_cell_centers(self):
        frame = clay.frames()['GTF']
        rows, cols = clay.grid_indices(frame)
        self.assertEqual(rows.shape, (80, 80))
        xmin, ymin, xmax, ymax = frame['bounds']
        project = Transformer.from_crs(frame['crs'], clay.IGH, always_xy=True)
        for i, j in [(0, 0), (12, 45), (79, 79)]:
            x, y = project.transform(xmin + (j + .5) * (xmax - xmin) / 80,
                                     ymax - (i + .5) * (ymax - ymin) / 80)
            self.assertAlmostEqual((x + 19949750) // 250, cols[i, j])
            self.assertAlmostEqual((8361000 - y) // 250, rows[i, j])

    def test_vrt_paths_are_not_arbitrary_resources(self):
        good = 'clay_0-5cm_mean/tileSG-010-018/tileSG-010-018_1-1.tif'
        self.assertTrue(clay.TILE.fullmatch(good))
        with patch('urllib.request.build_opener') as opener:
            for bad in ['../' + good, 'https://example.com/' + good, '/vsifile/a', 'file:///a',
                        good + '?key=x', good.replace('018', '019', 1)]:
                with self.assertRaises(ValueError):
                    clay.download(bad)
            opener.assert_not_called()

    def test_offline_inputs_match_manifest(self):
        with patch.object(clay, 'download', side_effect=AssertionError('Offline only')):
            sites = clay.clay_sites()
        self.assertEqual(set(sites), set(clay.frames()))
        self.assertEqual(len(sites), 24)
        manifest = json.loads((clay.DATA / 'manifest.json').read_text())
        self.assertTrue(manifest['tile_sha256'])
        for key, digest in manifest['tile_sha256'].items():
            self.assertTrue(clay.TILE.fullmatch(key))
            self.assertRegex(digest, r'^[0-9a-f]{64}$')
        with np.load(clay.DATA / 'samples.npz', allow_pickle=False) as samples:
            for key, result in sites.items():
                valid = samples[key][samples[key] != -32768]
                self.assertEqual(result['coverage'], valid.size / 6400)
                expected = float(valid.mean()) / 10 if valid.size >= 3200 else None
                self.assertEqual(result['clay_pct'], expected)

    def test_corruption_rejected_before_loading(self):
        read_bytes = Path.read_bytes

        def damaged(path):
            original = read_bytes(path)
            return original + b'x' if path.name == 'samples.npz' else original

        with patch.object(Path, 'read_bytes', damaged), self.assertRaisesRegex(ValueError, 'mismatch'):
            clay.clay_sites()
