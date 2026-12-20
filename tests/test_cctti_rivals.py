"""Check the new geography, formula conventions and paired site analysis."""
import csv
import json
import sys
import unittest
from pathlib import Path

import numpy as np
from pyproj import Geod, Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
import cctti_rivals as trial


def synthetic(first, second, count=12):
    return [dict(year=y, code=str(i), simple=.75, savi=.75 - delta, msavi2=.75 - delta,
                 ndvi=.75, simple0=.75, ndvi0=.75, exclusion=None, bright_share=0.)
            for y, delta in zip(trial.YEARS, (first, second)) for i in range(count)]


class RivalsTest(unittest.TestCase):
    def test_geographic_holdout(self):
        old = set()
        for records in (trial.prior.sites(), trial.transfer.sites()):
            old.update((v['lon'], v['lat']) for v in records.values())
        inventory = trial.prior.read_json(trial.ROOT / 'docs/evidence/reference-scenes.json')
        for key in ['cctti-0', 'cctti-1', 'cctti-2']:
            frame = inventory['scenes'][key]
            west, south, east, north = frame['bounds']
            old.add(Transformer.from_crs(frame['crs'], 'EPSG:4326', always_xy=True).transform(
                (west + east) / 2, (north + south) / 2))
        self.assertEqual(len(old), 39)
        frames = trial.frames()
        unique = [{(v['lon'], v['lat']) for v in frames.values() if v['year'] == y} for y in trial.YEARS]
        self.assertEqual(unique[0], unique[1])
        self.assertEqual(len(unique[0]), 24)
        ellipsoid = Geod(ellps='WGS84')
        for pt in unique[0]:
            self.assertGreater(min(ellipsoid.inv(*pt, *other)[2] for other in old), 44000)
            old.add(pt)

    def test_known_reflectances(self):
        b = {key: np.array(v, dtype=np.float32) for key, v in
             dict(B02=[.1, .1, .1], B04=[.2, .2, .2], B08=[.6, .2, .1], B11=[.2, .1, .6]).items()}
        a = trial.formulas(b)
        np.testing.assert_allclose(a['savi'], [1.5 * .4 / 1.3, 0., -1.5 * .1 / .8], atol=1e-7)
        expected = [(2.2 - np.sqrt(1.64)) / 2, 0., (1.2 - np.sqrt(2.24)) / 2]
        np.testing.assert_allclose(a['msavi2'], expected, atol=1e-7)
        self.assertEqual(a['simple'][0], a['ndvi'][0])
        self.assertGreater(a['simple'][-1], a['ndvi'][-1])
        self.assertLess(a['simple'][-1], 0.)
        self.assertAlmostEqual(a['simple'][-1], (-.1 / .301) * (1 - .6 / 1.001), places=6)
        self.assertAlmostEqual(a['simple0'][0], .5, places=6)

    def test_atlas_controls(self):
        trial.transfer.controls()

    def test_input_checks(self):
        b = {k: np.array([1000], dtype='uint16') for k in trial.transfer.BANDS}
        with self.assertRaises(ValueError):
            trial.formulas(b)
        b = {k: np.array([.20], dtype='float32') for k in trial.transfer.BANDS}
        b['B02'][0] = np.nan
        with self.assertRaises(ValueError):
            trial.formulas(b)

    def test_eligibility_and_sensitivity(self):
        rows = synthetic(.02, .02, 13)
        rows[0]['exclusion'] = 'Too few class pixels'
        rows[1]['bright_share'] = .0501
        rows[2]['bright_share'] = .05
        result = trial.summary(rows)
        self.assertEqual(result['eligible'], 25)
        self.assertEqual(result['flagged'], ['2020-1'])
        self.assertEqual(result['brightness_check']['savi']['direction'], 'insufficient')
        self.assertEqual(result['main']['savi']['direction'], 'simple')
        self.assertEqual(result['no_epsilon']['ndvi']['direction'], 'unresolved')

    def test_years_and_clusters(self):
        rows = synthetic(.03, -.01)
        for i, r in enumerate(rows):
            r['savi'] += .0005 * (i % 12) * (1 if i < 12 else -1)
        s = trial.compare(rows, 'savi')
        self.assertEqual(s['locations'], 12)
        self.assertEqual(s['paired_locations'], 12)
        self.assertEqual(s['confidence_pct'], 97.5)
        np.testing.assert_allclose(s['interval'], [.01, .01], atol=1e-12)
        self.assertEqual(s['direction'], 'unresolved')
        self.assertEqual(trial.compare(rows, 'ndvi')['confidence_pct'], 95.)
        self.assertAlmostEqual(trial.compare(synthetic(.03, .01, 14)[2:], 'savi')['mean'], .02)

    def test_practical_rules_in_both_directions(self):
        for delta, winner in [(.02, 'simple'), (-.02, 'savi')]:
            s = trial.compare(synthetic(delta, delta), 'savi')
            self.assertEqual(s['practical'], winner)
            self.assertEqual(s['direction'], winner)
        s = trial.compare(synthetic(.002, .002), 'msavi2')
        self.assertEqual(s['practical'], 'neither')
        self.assertEqual(s['direction'], 'simple')

    def test_duplicate_rejected(self):
        rows = synthetic(.002, .004)
        with self.assertRaises(ValueError):
            trial.compare(rows + rows[:1], 'savi')

    def test_exact_endpoints_tie(self):
        for x in (.74, .76):
            self.assertEqual(trial.practical_result(.75 - x), 'ties')
            result = trial.compare(synthetic(.75 - x, .75 - x), 'savi')
            self.assertEqual(result['annual']['2020']['ties'], 12)
            self.assertEqual(result['practical'], 'neither')
        self.assertEqual(trial.practical_result(.01000000001), 'wins')
        self.assertEqual(trial.practical_result(-.01000000001), 'losses')

    def test_pass_audit(self):
        sample = dict(window=['2020-03-01', '2020-04-15'], reason='No qualifying scene')
        failed = dict(ids=['S2B_16SGJ_20200325_1_L2A'], coverage=1., kept=.799)
        passed = dict(ids=['S2A_16SGJ_20200330_1_L2A'], coverage=.99, kept=.8)
        trial.check_passes('test', dict(sample, passes=[failed]))
        trial.check_passes('test', dict(sample, passes=[failed, passed], ids=passed['ids']))
        for passes in ([], [passed], [failed, failed], [dict(failed, coverage=.7)],
                       [dict(failed, ids=['S2B_16SGJ_20200625_1_L2A'])]):
            with self.assertRaises(ValueError):
                trial.check_passes('test', dict(sample, passes=passes))
        with self.assertRaises(ValueError):
            trial.check_passes('test', dict(sample, passes=[passed, failed], ids=failed['ids']))

    def test_coastal_verification(self):
        from contextlib import ExitStack
        from rasterio.io import MemoryFile
        from rasterio.transform import from_origin
        with ExitStack() as stack:
            def tile(values):
                mem = stack.enter_context(MemoryFile())
                with mem.open(driver='GTiff', width=10, height=10, dtype='uint8', count=1,
                              transform=from_origin(15, 315, 30, 30), crs='EPSG:5070') as dst:
                    dst.write(values, 1)
                return mem.name

            chip = np.full((10, 10), 24, dtype=np.uint8)
            chip[1:3, :] = 0
            source = tile(chip)
            dest = stack.enter_context(MemoryFile()).name
            bounds = (15, 15, 315, 315)
            with self.assertRaisesRegex(ValueError, 'Incomplete mosaic'):
                trial.mirror.native_clip([source], bounds, dest)
            chip[0] = 0
            trial.mirror.native_clip([source], bounds, dest, check=tile(chip))
            for y, x, v in [(5, 5, 0), (5, 5, 1), (0, 6, 1)]:
                changed = chip.copy()
                changed[y, x] = v
                with self.assertRaisesRegex(ValueError, 'grids differ'):
                    trial.mirror.native_clip([source], bounds, dest, check=tile(changed))

    def test_offline_replay(self):
        from plot_cctti_rivals import render
        from xml.etree import ElementTree

        rows = trial.score_rows()
        self.assertEqual(len(rows), 48)
        with (trial.OUT / 'scores.csv').open() as handle:
            saved = list(csv.DictReader(handle))
        self.assertEqual(len(rows), len(saved))
        for row, expected in zip(rows, saved):
            self.assertEqual(set(row), set(expected))
            for k, v in row.items():
                if isinstance(v, float):
                    self.assertAlmostEqual(v, float(expected[k]), places=12)
                else:
                    self.assertEqual('' if v is None else str(v), expected[k])
            for rival in trial.RIVALS:
                if row['exclusion']:
                    self.assertIsNone(row[rival])
                else:
                    self.assertAlmostEqual(row['vs_' + rival], row['simple'] - row[rival])

        def match(a, b):
            if isinstance(a, dict):
                self.assertEqual(set(a), set(b))
                for k in a:
                    match(a[k], b[k])
            elif isinstance(a, list):
                self.assertEqual(len(a), len(b))
                for v, w in zip(a, b):
                    match(v, w)
            elif isinstance(a, float):
                self.assertAlmostEqual(a, b, places=12)
            else:
                self.assertEqual(a, b)

        results = trial.summary(rows)
        match(results, json.loads((trial.OUT / 'summary.json').read_text()))
        svg = render(rows, trial.frames(), results)
        self.assertEqual(svg, (trial.OUT / 'differences.svg').read_text())
        points = ElementTree.fromstring(svg).findall('.//*[@class="observation"]')
        self.assertEqual(len(points), 2 * results['eligible'])
