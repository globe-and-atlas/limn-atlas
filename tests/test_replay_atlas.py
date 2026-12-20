import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
from prepare_reference_replay import decode
from replay_atlas import variants, verify_inputs, ROOT


class ReplayTests(unittest.TestCase):
    def test_tint_is_invertible(self):
        rgb = np.array([[[.1, .2, .3], [.2, .4, .5], [.4, .5, .6]]], dtype=np.float32)
        out = rgb.copy()
        out[0, 0] = rgb[0, 0]*.4 + np.array([0, 1, 1])*.6
        out[0, 1] = rgb[0, 1]*.75 + np.array([1, 0, 1])*.25
        t, b = decode(rgb, (out * 255).astype('uint8'))
        self.assertEqual(t.tolist(), [[True, False, False]])
        self.assertEqual(b.tolist(), [[False, True, False]])
        with self.assertRaises(ValueError):
            decode(rgb, np.zeros_like(out, dtype=np.uint8))

    def test_fails_closed_on_altered_input(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / 'evidence/replay'
            p.mkdir(parents=True)
            (p / 'SHA256SUMS').write_text('invalid  value\n')
            (Path(tmp) / 'value').write_text('tamper')
            with self.assertRaisesRegex(ValueError, 'Checksum mismatch'):
                verify_inputs(Path(tmp))

    def test_gate_exclusion_does_not_drop_rows(self):
        b = {'B03': np.array([.4, .15]), 'B08': np.array([.1, .1]), 'B11': np.array([.03, .03])}
        stages = dict(variants('tfidi', b))
        self.assertEqual(len(stages['full']), 2)
        self.assertGreater(stages['without upper'][0], 0)
        self.assertEqual(stages['full'][0], 0)
        self.assertGreater(stages['full'][1], 0)

    def test_manifest(self):
        self.assertGreaterEqual(verify_inputs(ROOT), 51)
