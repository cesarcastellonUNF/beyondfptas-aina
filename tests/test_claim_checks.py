# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Test failure cases that can be hidden by means and missing-response handling."""
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('claims',Path(__file__).resolve().parents[1]/'aina_analysis/verify_claims.py')
claims=importlib.util.module_from_spec(spec);spec.loader.exec_module(claims)

class ClaimCheckTests(unittest.TestCase):
    def row(self,**changes):
        row=dict(arm='residual_fptas',mean_reward_delta=1.,mean_exposure_delta=-1.,
                 mean_observed_response_delta=0.,response_pairs=100,n=100,
                 response_censored_events=10,deployment_failures=0)
        row.update(changes);return row

    def test_zero_response_delay_is_observed(self):
        self.assertTrue(claims.screen_pass(self.row(),dict(response_censored_events=10)))

    def test_missing_pairs_or_delay_fail(self):
        for changes in (dict(response_pairs=99),dict(mean_observed_response_delta=None)):
            self.assertFalse(claims.screen_pass(self.row(**changes),dict(response_censored_events=10)))

    def test_worse_censored_count_fails(self):
        self.assertFalse(claims.screen_pass(self.row(response_censored_events=11),dict(response_censored_events=10)))

    def test_same_mean_does_not_establish_episode_identity(self):
        a=[dict(reward=1),dict(reward=3)];b=[dict(reward=2),dict(reward=2)]
        self.assertEqual(sum(r['reward'] for r in a),sum(r['reward'] for r in b))
        self.assertFalse(all(claims.same_outcomes(x,y) for x,y in zip(a,b)))

    def test_identity_ignores_only_method_identifiers(self):
        a=dict(arm='a',episode_id='a-0',reward=1,root_host_steps=4)
        b=dict(arm='b',episode_id='b-0',reward=1,root_host_steps=4)
        self.assertTrue(claims.same_outcomes(a,b))
        b['root_host_steps']=5;self.assertFalse(claims.same_outcomes(a,b))

if __name__=='__main__':unittest.main()
