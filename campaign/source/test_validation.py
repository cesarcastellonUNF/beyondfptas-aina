import itertools
import math
from pathlib import Path
import random
import sys
import unittest
from planning import Candidate, select, opening, EventTracker, price_bundles


def item(identifier,group,profit,cost):
    return Candidate(identifier,group,tuple((f'Decoy{k}',group) for k in range(cost)),profit)


def enumerate_opt(items,budget):
    best=0.
    for bits in itertools.product([0,1],repeat=len(items)):
        chosen=[i for i,b in zip(items,bits) if b]
        if len({i.group for i in chosen})!=len(chosen):continue
        if sum(i.cost for i in chosen)<=budget:
            best=max(best,sum(i.profit for i in chosen))
    return best


class PlanningTests(unittest.TestCase):
    def test_infeasible_maximum_does_not_erase_affordable_item(self):
        chosen=select([item('a','a',10000,2),item('b','b',1,1)],1)
        self.assertEqual([i.id for i in chosen],['b'])

    def test_mutual_exclusion(self):
        chosen=select([item('a','shared',64,2),item('b','shared',87.04,4)],6)
        self.assertEqual([i.id for i in chosen],['b'])
        self.assertEqual(len(opening(chosen,{'shared':1})),4)

    def test_multiple_choice_exact_and_approximation(self):
        rng=random.Random(81)
        for _ in range(150):
            items=[item(str(i),'g'+str(i//2),rng.random()*20,rng.randint(1,6)) for i in range(7)]
            C=rng.randint(0,14)
            optimum=enumerate_opt(items,C)
            exact=select(items,C,'exact');approx=select(items,C,'fptas')
            self.assertAlmostEqual(sum(i.profit for i in exact),optimum)
            self.assertGreaterEqual(sum(i.profit for i in approx)+1e-8,.9*optimum)
            self.assertLessEqual(sum(i.cost for i in approx),C)
            self.assertEqual(len({i.group for i in approx}),len(approx))

    def test_reject_invalid_inputs(self):
        for eps in [0,-1,1,float('nan')]:
            with self.assertRaises(ValueError):select([],1,epsilon=eps)
        for value in [-1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):select([item('a','a',value,1)],1)
        with self.assertRaises(ValueError):select([],1.2)
        with self.assertRaises(ValueError):select([item('a','a',1,1),item('b','b',1,1),
                                                  Candidate('c','c',(('d','a'),),1)],3)

    def test_zero_profit_and_empty_instance(self):
        self.assertEqual(select([],1),[])
        self.assertEqual(select([item('a','a',0,1)],1),[])
        self.assertEqual(select([item('a','a',1,1)],0),[])

    def test_random_can_select_zero_profit_and_is_reproducible(self):
        items=[item('a','a',0,1),item('b','b',2,1)]
        a=select(items,2,'random',rng=random.Random(3))
        b=select(items,2,'random',rng=random.Random(3))
        self.assertEqual(a,b);self.assertEqual(len(a),2)


class EventTests(unittest.TestCase):
    def test_reinfection_is_new_event(self):
        t=EventTracker();t.advance(1,{'User1':2},{'User1'})
        t.advance(2,{},set(),'Restore','User1',True)
        t.advance(3,{'User1':2},set());events=t.finish(4)
        self.assertEqual(len(events),2)
        self.assertEqual(events[0]['detection_delay'],0)
        self.assertEqual(events[0]['response_delay'],1)
        self.assertEqual(events[0]['remediation_delay'],1)
        self.assertIsNone(events[1]['response_delay'])
        self.assertIsNone(events[1]['detection_delay'])
        self.assertTrue(events[1]['response_censored'])
        self.assertEqual(events[1]['followup'],1)

    def test_failed_attempt_does_not_count_remediation(self):
        t=EventTracker();t.advance(1,{'Enterprise0':2},set())
        t.advance(2,{'Enterprise0':2},set(),'Restore','Enterprise0',False)
        e=t.finish(4)[0]
        self.assertEqual(e['response_delay'],1)
        self.assertIsNone(e['remediation_delay']);self.assertTrue(e['detection_censored'])

    def test_last_step_compromise_is_censored_at_zero_followup(self):
        t=EventTracker();t.advance(3,{'User1':1},set());e=t.finish(3)[0]
        self.assertEqual(e['followup'],0);self.assertIsNone(e['detection_delay'])

    def test_false_alert_and_excluded_initial_host(self):
        t=EventTracker();t.advance(1,{'User0':2},{'User0','User1'})
        self.assertEqual(t.finish(1),[]);self.assertEqual(t.false_alert_host_steps,1)


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        cls.repo=os.environ.get('CAGE2_REPO')
        if not cls.repo:raise unittest.SkipTest('set CAGE2_REPO to enable simulator checks')
        import evaluate
        cls.e=evaluate;evaluate.load_simulator(cls.repo)

    def test_seed_repeatability_and_reward_accounting(self):
        ids=dict(episode_id='seed-test',phase='test',repeat=0,red='B_lineAgent',horizon=30,
                 budget=0,arm='reactive',episode=0)
        a=self.e.episode('B_lineAgent',729,30,[],ids,0)
        b=self.e.episode('B_lineAgent',729,30,[],ids,0)
        self.assertEqual(a,b)
        self.assertAlmostEqual(a['reward'],-a['confidentiality_loss']-a['availability_loss']-a['action_loss'])

    def test_wrapper_order_and_reward_calculator_survives_reset(self):
        a=self.e.Adapter('B_lineAgent',27)
        self.assertEqual(len(a.obs),52);self.assertEqual(len(a.actions),145)
        old=a.cy.environment_controller.agent_interfaces['Blue'].reward_calculator
        a.step(a.monitor);a.env.reset()
        self.assertIs(old,a.cy.environment_controller.agent_interfaces['Blue'].reward_calculator)
        a.obs=a.env.reset();a.step(a.monitor)

    def test_probe_and_plans_have_no_duplicate_or_cross_group_placements(self):
        catalog,probes,weights=self.e.probe_catalog()
        self.assertFalse(any(p['accepted'] and p['port_collision'] for p in probes))
        losses={h:1. for h in weights}
        for arm in self.e.ARMS:
            queue,audit=self.e.build_plan(arm,catalog,losses,weights,8,.4,.1,81)
            self.assertLessEqual(len(queue),8);self.assertEqual(len(queue),len(set(queue)))


if __name__=='__main__':unittest.main()
