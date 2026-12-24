# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Check the block-level interval contract and prevent accidental episode-level CIs."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('submission', Path(__file__).resolve().parents[1]/'aina_analysis/reproduce_submission.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class ContrastTests(unittest.TestCase):
    def test_five_identical_blocks_have_zero_width(self):
        result = module.contrast([-2.0]*5)
        self.assertEqual((result['mean'],result['ci95_low'],result['ci95_high']),(-2,-2,-2))

    def test_interval_uses_four_degrees_of_freedom(self):
        result = module.contrast([1,2,3,4,5])
        self.assertAlmostEqual(result['mean'],3)
        self.assertAlmostEqual(result['ci95_high']-3,1.963243161477561,places=10)

    def test_rejects_episode_count_and_missing_blocks(self):
        for values in ([1]*100,[1]*4,[1,2,3,4,float('nan')]):
            with self.assertRaises(ValueError):module.contrast(values)

if __name__ == '__main__':unittest.main()
