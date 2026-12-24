# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Verify screen, selector, calibration and source claims from canonical records.

This is archived-data verification, not a new simulator campaign. The recorded
source and evidence are read without modification.
"""
from collections import defaultdict
from itertools import product
from pathlib import Path
import argparse
import csv
import hashlib
import json
import math
import statistics
import tarfile

ROOT = Path(__file__).resolve().parents[1]
FROZEN = 'residual_fptas'
SELECTORS = ('residual_fptas','residual_exact','greedy_value','greedy_density')
REDS = ('B_lineAgent','RedMeanderAgent')

def require(condition, message):
    if not condition:
        raise ValueError(message)

def screen_pass(row, baseline, reward_min=0., response_max=1., exposure_max=0.):
    """Recorded count-based descriptive screen; zero observed delay is valid."""
    delay = row['mean_observed_response_delta']
    return (row['arm'] != 'reactive' and delay is not None
            and row['response_pairs'] == row['n']
            and row['mean_reward_delta'] >= reward_min
            and delay <= response_max
            and row['mean_exposure_delta'] <= exposure_max
            and row['response_censored_events'] <= baseline['response_censored_events']
            and row['deployment_failures'] == 0)

def same_outcomes(a, b):
    """Compare every episode-summary field except method-specific identifiers."""
    return ({k:v for k,v in a.items() if k not in ('arm','episode_id')}
            == {k:v for k,v in b.items() if k not in ('arm','episode_id')})

def close(a,b):
    return math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-10)

def save_csv(path, rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path,default=ROOT/'campaign')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    evidence,out=args.evidence.resolve(),args.out.resolve()
    if evidence==out or evidence in out.parents:parser.error('Output must be outside evidence')
    if out.exists() and any(out.iterdir()):parser.error('Output must be new or empty')
    raw=evidence/'raw/results_main'
    if not (raw/'episodes.jsonl').exists():parser.error('Run tools/prepare_evidence.py first')
    episodes=[json.loads(line) for line in (raw/'episodes.jsonl').open()]
    plans=[json.loads(line) for line in (raw/'plans.jsonl').open()]
    protocol=json.loads((raw/'protocol.json').read_text())
    config=protocol['config']
    require((config['episodes'],config['calibration'],config['repeats'],config['steps'],
             config['budgets'],config['q'],config['epsilon'],config['seed'])
            == (100,40,5,[100],[4,8],.4,.1,730001),'Unexpected campaign protocol')
    require(len(config['arms'])==9 and config['reds']==list(REDS),'Unexpected arms/attackers')
    cells=defaultdict(dict);calibration=defaultdict(list)
    for episode in episodes:
        if episode['phase']=='calibration':
            calibration[episode['repeat'],episode['red']].append(episode)
        else:
            key=episode['repeat'],episode['red'],episode['budget'],episode['arm']
            require(episode['seed'] not in cells[key],'Duplicate episode seed')
            cells[key][episode['seed']]=episode
        red_index=REDS.index(episode['red'])
        expected_seed=730001+episode['repeat']*100000+red_index*10000+episode['episode']
        if episode['phase']=='calibration':expected_seed+=5000000
        require(episode['seed']==expected_seed,'Seed-scheme mismatch')
        require(episode['steps_observed']==100,'Unexpected episode horizon')
    require(len(cells)==180 and all(len(v)==100 for v in cells.values()),'Incomplete evaluation cells')
    require(len(calibration)==10 and all(len(v)==40 for v in calibration.values()),'Incomplete calibration')
    plan_index={(p['repeat'],p['red'],p['budget'],p['arm'],p['episode']):p for p in plans}
    require(len(plan_index)==len(plans)==18000,'Incomplete or duplicate plans')

    summary=[]
    for (rep,red,cap,arm),items in sorted(cells.items()):
        base=cells[rep,red,cap,'reactive']
        require(items.keys()==base.keys(),'Unmatched reset seeds')
        pairs=[r['response_mean_observed_delay']-base[s]['response_mean_observed_delay']
               for s,r in items.items() if r['response_mean_observed_delay'] is not None
               and base[s]['response_mean_observed_delay'] is not None]
        row=dict(repeat=rep,red=red,budget=cap,arm=arm,n=len(items),
                 mean_reward_delta=statistics.mean(r['reward']-base[s]['reward'] for s,r in items.items()),
                 mean_exposure_delta=statistics.mean(r['root_host_steps']-base[s]['root_host_steps'] for s,r in items.items()),
                 mean_observed_response_delta=statistics.mean(pairs) if pairs else None,
                 response_pairs=len(pairs),response_censored_events=sum(r['response_censored_events'] for r in items.values()),
                 deployment_failures=sum(len(r['deployment_failures']) for r in items.values()))
        baseline=dict(response_censored_events=sum(r['response_censored_events'] for r in base.values()))
        row['preliminary_rule_pass']=screen_pass(row,baseline)
        summary.append(row)
    archived_summary={(int(r['repeat']),r['red'],int(r['budget']),r['arm']):r
                      for r in csv.DictReader((raw/'summary.csv').open())}
    for row in summary:
        old=archived_summary[row['repeat'],row['red'],row['budget'],row['arm']]
        for field in ('n','mean_reward_delta','mean_exposure_delta','mean_observed_response_delta',
                      'response_pairs','response_censored_events','deployment_failures'):
            require(close(row[field],old[field]),f'Summary mismatch: {field}')
        require(str(row['preliminary_rule_pass'])==old['preliminary_rule_pass'],'Screen mismatch')

    index={(r['repeat'],r['red'],r['budget'],r['arm']):r for r in summary}
    grid=[];frozen=[]
    for red,cap,arm in product(REDS,(4,8),config['arms']):
        if arm=='reactive':continue
        rows=[index[rep,red,cap,arm] for rep in range(5)]
        for reward_min,response_max,exposure_max in product((0.,3.,5.),(0.,.5,1.,2.),(0.,5.,15.)):
            passes=sum(screen_pass(r,index[r['repeat'],red,cap,'reactive'],reward_min,response_max,exposure_max)
                       for r in rows)
            grid.append(dict(red=red,budget=cap,arm=arm,reward_gain_min=reward_min,
                             response_delay_increase_max=response_max,exposure_increase_max=exposure_max,
                             passing_repeats=passes,total_repeats=5))
        if arm==FROZEN:
            counts=[r['passing_repeats'] for r in grid if r['red']==red and r['budget']==cap and r['arm']==arm]
            frozen.append(dict(red=red,budget=cap,nominal_passing_repeats=sum(r['preliminary_rule_pass'] for r in rows),
                               threshold_combinations=len(counts),sensitivity_min=min(counts),sensitivity_max=max(counts)))
    old_grid={tuple(r[k] for k in ('red','budget','arm','reward_gain_min','response_delay_increase_max','exposure_increase_max')):r
              for r in csv.DictReader((evidence/'analysis/acceptance_sensitivity.csv').open())}
    for row in grid:
        key=(row['red'],str(row['budget']),row['arm'],str(row['reward_gain_min']),
             str(row['response_delay_increase_max']),str(row['exposure_increase_max']))
        require(row['passing_repeats']==int(old_grid[key]['passing_repeats']),'Sensitivity mismatch')
    require(len(grid)==1152,'Unexpected sensitivity-grid size')
    require([(r['nominal_passing_repeats'],r['sensitivity_min'],r['sensitivity_max']) for r in frozen]
            == [(5,4,5),(5,0,5),(5,2,5),(2,2,4)],'Manuscript screen counts differ')

    identity=[];calibration_checks=adaptive_checks=0
    for other in SELECTORS[1:]:
        n=equal_plans=equal_outcomes=0
        for rep,red,cap in product(range(5),REDS,(4,8)):
            a,b=cells[rep,red,cap,FROZEN],cells[rep,red,cap,other]
            for seed in a:
                n+=1;episode=a[seed]['episode']
                equal_outcomes+=same_outcomes(a[seed],b[seed])
                equal_plans+=(plan_index[rep,red,cap,FROZEN,episode]['queue']
                              ==plan_index[rep,red,cap,other,episode]['queue'])
        require(n==equal_plans==equal_outcomes==2000,'Calibrated selectors differ')
        identity.append(dict(comparator=other,matched_evaluations=n,identical_ordered_plans=equal_plans,
                             identical_episode_outcomes=equal_outcomes,excluded_fields='arm;episode_id'))
    for (rep,red),records in calibration.items():
        hosts=records[0]['host_losses']
        losses={h:statistics.mean(r['host_losses'][h] for r in records) for h in hosts}
        for cap,arm,episode in product((4,8),SELECTORS,range(100)):
            p=plan_index[rep,red,cap,arm,episode]
            require(all(close(p['values'][h],losses[h]) for h in hosts),'Frozen calibration differs')
            require(p['q']==.4 and p['epsilon']==.1,'Unexpected q or epsilon')
            require(p['cost']==(3 if cap==4 else 6),'Unexpected frozen opening length')
            calibration_checks+=1
        for cap in (4,8):
            adaptive={h:1. for h in hosts}
            for episode in range(100):
                p=plan_index[rep,red,cap,'adaptive_fptas',episode]
                require(all(close(p['values'][h],adaptive[h]) for h in hosts),'Adaptive update differs')
                r=next(r for r in cells[rep,red,cap,'adaptive_fptas'].values() if r['episode']==episode)
                for h in hosts:adaptive[h]+=(r['host_losses'][h]-adaptive[h])/(episode+1)
                adaptive_checks+=1

    source_checks=0
    with tarfile.open(evidence/'simulator_snapshot/cage2-source-anonymous.tar.gz') as archive:
        members={m.name.removeprefix('./'):m for m in archive.getmembers() if m.isfile()}
        for path,expected in protocol['simulator_source_sha256'].items():
            stream=archive.extractfile(members[path])
            require(hashlib.file_digest(stream,'sha256').hexdigest()==expected,'Simulator source differs: '+path)
            source_checks+=1
    require(source_checks==355,'Unexpected simulator source inventory')
    require(sum(r['deployment_successes'] for r in episodes)==76890,'Deployment count differs')
    require(all(not r['deployment_failures'] for r in episodes),'Failed deployment found')
    report=dict(archived_data_verification=True,simulator_rerun=False,
                episode_summaries_recomputed=len(summary),summary_values_match_archive=True,
                sensitivity_rows_recomputed=len(grid),sensitivity_values_match_archive=True,
                calibrated_plan_values_checked=calibration_checks,adaptive_updates_checked=adaptive_checks,
                simulator_source_files_matched=source_checks,successful_deployments=76890,
                frozen_screen_results=frozen,selector_equivalence=identity,
                outcome_identity_scope='Every episode-summary field except arm and episode_id; timings and per-step trajectories are not asserted identical')
    out.mkdir(parents=True,exist_ok=True)
    save_csv(out/'screen_repetitions.csv',summary)
    save_csv(out/'screen_sensitivity.csv',grid)
    save_csv(out/'screen_summary.csv',frozen)
    save_csv(out/'selector_equivalence.csv',identity)
    (out/'claims_verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
