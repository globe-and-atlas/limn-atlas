"""Exercise the COG range reader entirely in memory."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np
import rasterio
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
import cctti_ranges as ranges


class RangeTests(unittest.TestCase):
    url = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/fixture/B02.tif'

    def test_rejects_unexpected_host(self):
        for u in ['http://example.org/B02.tif', self.url + '?foo=bar', self.url.replace('amazonaws', 'example')]:
            with self.assertRaises(ValueError):
                ranges.RangeReader(u)

    def test_seeks_and_boundaries(self):
        data = bytes(range(251)) * 2900
        with patch.object(ranges, 'part', lambda path, a, b: (data[a:b+1], len(data), 'etag')):
            f = ranges.RangeReader(self.url)
            self.assertEqual(f.read(256), data[:256])
            f.seek(-30, 1)
            self.assertEqual(f.read(590000), data[226:590226])
            self.assertEqual(f.tell(), 590226)
            f.seek(-2, 2)
            self.assertEqual(f.read(30), data[-2:])
            self.assertEqual(f.read(1), b'')
            with self.assertRaises(ValueError):
                f.seek(-1)

    def test_different_source_version_fails_closed(self):
        def load(path, start, end):
            return b'x' * (end - start + 1), 1000000, 'first' if start == 0 else 'second'
        with patch.object(ranges, 'part', load):
            f = ranges.RangeReader(self.url)
            with self.assertRaises(OSError):
                f.read(300000)

    def test_tiled_raster_through_opener(self):
        values = np.random.default_rng(415).integers(0, 10000, size=(768, 768), dtype='uint16')
        with MemoryFile() as mem:
            with mem.open(driver='GTiff', height=768, width=768, count=1, tiled=True,
                          blockxsize=512, blockysize=512, compress='DEFLATE', dtype='uint16',
                          crs='EPSG:32616', transform=from_origin(400000, 4400000, 20, 20)) as ds:
                ds.write(values, 1)
            data = mem.read()
        with patch.object(ranges, 'part', lambda path, a, b: (data[a:b+1], len(data), 'etag')):
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'), ranges.open_band(self.url) as src:
                np.testing.assert_array_equal(values, src.read(1))
