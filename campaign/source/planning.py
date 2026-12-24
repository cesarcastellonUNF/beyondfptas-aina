"""Budgeted, mutually exclusive bundle planning. No simulator dependency.

This is a corrected research variant, not the unchanged implementation behind
previous manuscript tables. Alternative bundles sharing hosts belong to one
group. Selection permits at most one alternative per group.
"""
from dataclasses import dataclass
import itertools
import math
import random


@dataclass(frozen=True)
class Candidate:
    id: str
    group: str
    placements: tuple  # (full action class name, hostname)
    profit: float

    @property
    def cost(self):
        return len(self.placements)


SPECS = (
    ('k1', 'op_server', {'Op_Server0': 2}),
    ('k2', 'op_server', {'Op_Server0': 4}),
    ('k3', 'enterprise', {'Enterprise0': 1, 'Enterprise1': 1, 'Enterprise2': 1}),
    ('k4', 'enterprise', {'Enterprise0': 3}),
    ('k5', 'op_hosts', {'Op_Host0': 1, 'Op_Host1': 1, 'Op_Host2': 1}),
    ('k6', 'users', {'User1': 1, 'User2': 1, 'User3': 1, 'User4': 1}),
    ('k7', 'defender', {'Defender': 1}),
)


def price_bundles(catalog, losses, q=.4):
    if not math.isfinite(q) or not 0 < q <= 1:
        raise ValueError('q must be finite and in (0,1]')
    if any(not math.isfinite(float(v)) or v < 0 for v in losses.values()):
        raise ValueError('losses must be finite and nonnegative')
    out = []
    for identifier, group, spec in SPECS:
        placements, profit = [], 0.
        for host, count in spec.items():
            available = catalog.get(host, ())[:count]
            placements.extend((name, host) for name in available)
            profit += losses.get(host, 0.) * (1 - (1-q)**len(available))
        if placements:
            out.append(Candidate(identifier, group, tuple(placements), profit))
    return out


def validate(items, budget):
    if type(budget) is not int or budget < 0:
        raise ValueError('budget must be a nonnegative integer')
    seen, group_hosts = set(), {}
    for item in items:
        if item.id in seen:
            raise ValueError('duplicate candidate identifier')
        seen.add(item.id)
        if not math.isfinite(item.profit) or item.profit < 0 or item.cost <= 0:
            raise ValueError('profits must be finite/nonnegative and costs positive')
        if len(set(item.placements)) != item.cost:
            raise ValueError('duplicate placement inside a bundle')
        group_hosts.setdefault(item.group, set()).update(h for _, h in item.placements)
    for ga, gb in itertools.combinations(group_hosts, 2):
        if group_hosts[ga] & group_hosts[gb]:
            raise ValueError('hosts overlap across mutually exclusive groups')
    return [i for i in items if i.cost <= budget]


def grouped(items):
    out = {}
    for item in items:
        out.setdefault(item.group, []).append(item)
    return list(out.values())


def select(items, budget, method='fptas', epsilon=.1, rng=None):
    """FPTAS/exact-DP both solve a multiple-choice additive surrogate.

    For m feasible items, rounding loss <=m*K and max feasible profit <=OPT.
    Zero-profit items are omitted, so unused capacity immediately returns to
    fallback. Random considers all feasible bundles, including zero-profit bundles.
    """
    items = validate(items, budget)
    if not math.isfinite(epsilon) or not 0 < epsilon < 1:
        raise ValueError('epsilon must be in (0,1)')
    if method != 'random':
        items = [i for i in items if i.profit > 0]
    if not items:
        return []
    groups = grouped(items)
    if method in ('greedy_value', 'greedy_density', 'random'):
        order = list(items)
        if method == 'random':
            (rng or random.Random(0)).shuffle(order)
        else:
            key = (lambda i: i.profit) if method == 'greedy_value' else (lambda i: i.profit/i.cost)
            order.sort(key=lambda i: (-key(i), i.id))
        chosen, used, cost = [], set(), 0
        for item in order:
            if item.group not in used and cost + item.cost <= budget:
                chosen.append(item); used.add(item.group); cost += item.cost
        return chosen
    if method == 'exact':
        dp = {0: (0., ())}  # exact cost -> (unscaled profit, choices)
        for group in groups:
            nxt = dict(dp)
            for cost, (profit, choices) in dp.items():
                for item in group:
                    nc = cost + item.cost
                    if nc <= budget and profit + item.profit > nxt.get(nc, (-1, ()))[0]:
                        nxt[nc] = (profit+item.profit, choices+(item,))
            dp = nxt
        _, (_, result) = max(dp.items(), key=lambda kv: (kv[1][0], -kv[0]))
        return list(result)
    if method != 'fptas':
        raise ValueError('unknown selector: '+method)
    scale = epsilon * max(i.profit for i in items) / len(items)
    dp = {0: (0, ())}  # scaled profit -> (minimum cost, choices)
    for group in groups:
        nxt = dict(dp)
        for profit, (cost, choices) in dp.items():
            for item in group:
                pi = math.floor(item.profit/scale)
                np, nc = profit+pi, cost+item.cost
                if pi and nc <= budget and nc < nxt.get(np, (math.inf, ()))[0]:
                    nxt[np] = (nc, choices+(item,))
        dp = nxt
    return list(dp[max(dp)][1])


def opening(items, weights):
    pairs = [p for i in items for p in i.placements]
    if len(set(pairs)) != len(pairs):
        raise AssertionError('overlapping selected actions')
    # Stable sort retains within-host probe order.
    return sorted(pairs, key=lambda pair: -weights[pair[1]])


class EventTracker:
    """Events observed at post-step boundaries. Response times use completion
    boundary of an attempted action. Recompromise starts a new event after an
    observed clearance; within-step remove/reinfect cannot be distinguished.
    Missing observations are stored as censored, never imputed as detections.
    """
    def __init__(self, excluded=('User0',)):
        self.excluded = set(excluded)
        self.active = {}
        self.events = []
        self.false_alert_host_steps = 0

    def advance(self, tick, footholds, alerts, action_name='', action_host=None, success=False):
        # Mark attempts only on events already present before this step.
        prior = set(self.active)
        if action_name in ('Restore', 'Remove') and action_host in prior:
            event = self.active[action_host]
            if event['response_tick'] is None:
                event['response_tick'] = tick
        for host in sorted(set(footholds)-self.excluded):
            if host not in self.active:
                event = dict(event_id=len(self.events), host=host, onset=tick,
                             detection_tick=None, response_tick=None, end_tick=None,
                             remediation_tick=None, censor_tick=None)
                self.events.append(event); self.active[host] = event
        for host in alerts-self.excluded:
            if host in self.active and host in footholds:
                if self.active[host]['detection_tick'] is None:
                    self.active[host]['detection_tick'] = tick
            elif host not in footholds:
                self.false_alert_host_steps += 1
        for host in list(self.active):
            if host not in footholds:
                event = self.active.pop(host)
                event['end_tick'] = tick
                if action_name in ('Restore', 'Remove') and action_host == host and success:
                    event['remediation_tick'] = tick
                self._finalize(event, tick)

    @staticmethod
    def _finalize(event, tick):
        event['censor_tick'] = tick
        for name in ('detection', 'response', 'remediation'):
            value = event[name+'_tick']
            event[name+'_delay'] = None if value is None else value-event['onset']
            event[name+'_censored'] = value is None
        event['followup'] = tick-event['onset']

    def finish(self, tick):
        for event in self.active.values():
            self._finalize(event, tick)
        self.active.clear()
        return self.events
