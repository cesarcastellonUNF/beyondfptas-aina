# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Recalculate AINA_v1 results from episode records; does not run CybORG."""
from pathlib import Path
from collections import defaultdict
import argparse
import csv
import hashlib
import json
import math
import platform
import statistics
import sys
from scipy.stats import t
import scipy

ROOT = Path(__file__).resolve().parents[1]
FROZEN = 'residual_fptas'
REDS = ('B_lineAgent', 'RedMeanderAgent')

def contrast(differences):
    if len(differences) != 5 or not all(math.isfinite(x) for x in differences):
        raise ValueError('A manuscript contrast requires five finite block differences')
    mean = statistics.mean(differences)
    half = float(t.ppf(.975, 4)) * statistics.stdev(differences) / math.sqrt(5)
    return dict(mean=mean, ci95_low=mean-half, ci95_high=mean+half,
                block_differences=differences)

def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def verify_expected_csv(name, rows):
    """Check every stored result column, including event rates and component means."""
    path = ROOT/'aina_analysis/expected_results'/(name+'.csv')
    with path.open() as f:
        expected = list(csv.DictReader(f))
    if len(rows) != len(expected):
        raise ValueError(f'{name}: row count differs')
    for actual, reference in zip(rows, expected):
        if actual.keys() != reference.keys():
            raise ValueError(f'{name}: columns differ')
        for key, value in actual.items():
            if str(value) == reference[key]:
                continue
            try:
                matches = math.isclose(float(value),float(reference[key]),rel_tol=1e-10,abs_tol=1e-10)
            except (TypeError, ValueError):
                matches = False
            if not matches:
                raise ValueError(f'{name}: mismatch in {key}: {value} versus {reference[key]}')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, default=ROOT/'campaign')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    evidence, out = args.evidence.resolve(), args.out.resolve()
    if evidence == out or evidence in out.parents:
        parser.error('Output must be outside the evidence directory')
    if out.exists() and any(out.iterdir()):
        parser.error('Output must be new or empty')
    path = evidence/'raw/results_main/episodes.jsonl'
    if not path.exists():
        parser.error('Run python tools/prepare_evidence.py first')
    records = [json.loads(line) for line in path.open()]
    if len(records) != 18400:
        raise ValueError('Expected the complete 18,400-record campaign')
    evaluation = [r for r in records if r['phase'] == 'evaluation']
    calibration = [r for r in records if r['phase'] == 'calibration']
    assert len(evaluation) == 18000 and len(calibration) == 400
    assert not {r['seed'] for r in evaluation} & {r['seed'] for r in calibration}
    cells = defaultdict(dict)
    for record in evaluation:
        key = record['red'], record['budget'], record['arm'], record['repeat']
        assert record['seed'] not in cells[key]
        cells[key][record['seed']] = record
    assert len(cells) == 180 and all(len(c) == 100 for c in cells.values())
    for red in REDS:
        for rep in range(5):
            # The baseline is duplicated by cap; it is not an extra replicate.
            a, b = cells[red,4,'reactive',rep], cells[red,8,'reactive',rep]
            assert a.keys() == b.keys()
            for seed in a:
                for field in ('reward','root_host_steps','action_loss','compromise_events'):
                    assert a[seed][field] == b[seed][field]

    def paired(red, cap_a, arm_a, cap_b, arm_b, field):
        blocks = []
        for rep in range(5):
            a, b = cells[red,cap_a,arm_a,rep], cells[red,cap_b,arm_b,rep]
            assert a.keys() == b.keys()
            if any(a[s][field] is None or b[s][field] is None for s in a):
                raise ValueError(f'Missing paired values: {red} {field}')
            blocks.append(statistics.mean(a[s][field]-b[s][field] for s in sorted(a)))
        return contrast(blocks)

    def select(red, cap, arm):
        return [r for rep in range(5) for r in cells[red,cap,arm,rep].values()]

    main_rows, budget_rows, rate_rows, components = [], [], [], []
    block_rows = []
    for red in REDS:
        for cap in (4,8):
            row = dict(red=red, cap=cap)
            for label, field in (('reward','reward'),('exposure','root_host_steps'),
                                 ('response_delay','response_mean_observed_delay')):
                estimate = paired(red,cap,FROZEN,cap,'reactive',field)
                row.update({label+'_'+k: estimate[k] for k in ('mean','ci95_low','ci95_high')})
                for rep, value in enumerate(estimate['block_differences']):
                    block_rows.append(dict(red=red,cap=cap,metric=label,repeat=rep,difference=value))
            main_rows.append(row)
            base, policy = select(red,cap,'reactive'), select(red,cap,FROZEN)
            bm = sum(r['response_censored_events'] for r in base)
            pm = sum(r['response_censored_events'] for r in policy)
            bn = sum(r['compromise_events'] for r in base)
            pn = sum(r['compromise_events'] for r in policy)
            rate_rows.append(dict(red=red,cap=cap,baseline_missing=bm,baseline_events=bn,
                                  policy_missing=pm,policy_events=pn,
                                  baseline_rate_percent=100*bm/bn,policy_rate_percent=100*pm/pn,
                                  rate_difference_percentage_points=100*(pm/pn-bm/bn),
                                  relative_rate_change_percent=100*((pm/pn)/(bm/bn)-1),
                                  missing_count_reduction_percent=100*(bm-pm)/bm,
                                  event_count_reduction_percent=100*(bn-pn)/bn))
            component = dict(red=red,cap=cap)
            for field in ('confidentiality_loss','availability_loss','action_loss','restore_attempts'):
                component['baseline_'+field] = statistics.mean(r[field] for r in base)
                component['policy_'+field] = statistics.mean(r[field] for r in policy)
                component['saving_'+field] = component['baseline_'+field]-component['policy_'+field]
            component['reward_gain'] = row['reward_mean']
            component['action_saving_share_percent'] = 100*component['saving_action_loss']/row['reward_mean']
            assert math.isclose(sum(component['saving_'+f] for f in
                ('confidentiality_loss','availability_loss','action_loss')),row['reward_mean'],abs_tol=1e-9)
            components.append(component)
        row = dict(red=red, contrast='cap8_minus_cap4')
        for label, field in (('reward','reward'),('exposure','root_host_steps')):
            estimate = paired(red,8,FROZEN,4,FROZEN,field)
            row.update({label+'_'+k:estimate[k] for k in ('mean','ci95_low','ci95_high')})
        row['mean_dominance'] = ('cap4' if row['reward_mean']<0 and row['exposure_mean']>0
                                 else 'neither' if row['reward_mean']>0 and row['exposure_mean']>0
                                 else 'see_two_means')
        budget_rows.append(row)

    m8 = next(c for c in components if c['red']==REDS[1] and c['cap']==8)
    c, a = m8['saving_confidentiality_loss']+m8['saving_availability_loss'], m8['saving_action_loss']
    sensitivity = [dict(weight=w,reward_gain=c+w*a,confidentiality_and_availability_saving=c,
                         weighted_action_saving=w*a) for w in (0,.5,1,2)]
    uniform = paired(REDS[1],4,'uniform_fptas',4,FROZEN,'root_host_steps')
    expected = json.loads((ROOT/'aina_analysis/expected_results/paper_values.json').read_text())
    # Expectations transcribed from the submitted paper, with the documented rate correction.
    for row in main_rows:
        e = expected['main'][f"{row['red']}:{row['cap']}"]
        for key, target in e.items():
            assert math.isclose(row[key],target,abs_tol=0.00001), (key,row[key],target)
    for row in budget_rows:
        for key, target in expected['budget'][row['red']].items():
            assert math.isclose(row[key],target,abs_tol=.00001), (key,row[key],target)
    assert math.isclose(m8['reward_gain'],9.1254,abs_tol=1e-9)
    assert math.isclose(m8['saving_action_loss'],6.620,abs_tol=1e-9)
    assert math.isclose(c,2.5054,abs_tol=1e-9)
    assert math.isclose(uniform['mean'],15.638,abs_tol=1e-9)
    assert sum(r['impact_attempts']+r['impact_successes']+r['availability_loss'] for r in records)==0
    report = dict(analysis='AINA v8.2 / AINA_v1.tex',simulator_rerun=False,
                  evaluation_records=len(evaluation),calibration_records=len(calibration),
                  blocks=5,confidence_intervals='paired block mean Student t, df=4, pointwise',
                  expected_numeric_results_match=True,
                  uniform_minus_frozen_Meander_cap4=uniform,
                  action_cost_majority_threshold=c/a,
                  response_rate_rounding_check=dict(section='New analysis: count--rate disagreement',
                    submitted_percentage_points=.51,correct_rounded_percentage_points=.50,
                    computed_percentage_points=rate_rows[-1]['rate_difference_percentage_points'],
                    submitted_rounding_matches=False),
                  environment=dict(python=platform.python_version(),scipy=scipy.__version__),
                  input_sha256=digest(path),submitted_tex_sha256=digest(ROOT/'paper/AINA_v1.tex'))
    out.mkdir(parents=True,exist_ok=True)
    for name, rows in (('main_results',main_rows),('budget_comparisons',budget_rows),
                       ('response_rates',rate_rows),('reward_components',components),
                       ('reward_reweighting',sensitivity),('paired_block_differences',block_rows)):
        if name != 'paired_block_differences':
            verify_expected_csv(name, rows)
        write_csv(out/(name+'.csv'),rows)
    (out/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__ == '__main__':
    main()
