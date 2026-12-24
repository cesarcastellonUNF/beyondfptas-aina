"""Aggregate independent process repetitions and show research tolerance grids.

Never treat all adaptive episodes as independent repetitions. A single-repeat
interval is left blank. Threshold grids are exploratory; no deployment safety
claims follow from passing them. Uses only the evaluator's recorded summaries.
"""
import argparse
import csv
from collections import defaultdict
import json
from pathlib import Path
import statistics
from scipy.stats import t as student_t


def save(path,rows):
    if not rows:return
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def aggregate(directory):
    directory=Path(directory)
    with (directory/'summary.csv').open() as f:records=list(csv.DictReader(f))
    groups=defaultdict(list)
    for r in records:
        groups[r['red'],int(r['horizon']),int(r['budget']),r['arm']].append(r)
    aggregate_rows=[];grid=[]
    for (red,horizon,budget,arm),rows in groups.items():
        if arm=='reactive':continue
        gains=[float(r['mean_reward_delta']) for r in rows]
        m=statistics.mean(gains);n=len(gains)
        half=(float(student_t.ppf(.975,n-1))*statistics.stdev(gains)/n**.5) if n>1 else None
        delays=[float(r['mean_observed_response_delta']) for r in rows if r['mean_observed_response_delta']]
        exposure=[float(r['mean_exposure_delta']) for r in rows]
        data=dict(red=red,horizon=horizon,budget=budget,arm=arm,independent_repeats=n,
                  mean_reward_gain=m,process_mean_ci95_low=m-half if half is not None else '',
                  process_mean_ci95_high=m+half if half is not None else '',
                  mean_exposure_delta=statistics.mean(exposure),
                  mean_observed_response_delta=statistics.mean(delays) if delays else '',
                  failed_deployments=sum(int(r['deployment_failures']) for r in rows))
        aggregate_rows.append(data)
        # Compare censoring counts against the corresponding reactive cell.
        base={int(r['repeat']):r for r in records if r['red']==red and int(r['horizon'])==horizon
              and int(r['budget'])==budget and r['arm']=='reactive'}
        for reward_min in [0.,3.,5.]:
            for response_max in [0.,.5,1.,2.]:
                for exposure_max in [0.,5.,15.]:
                    passes=0
                    for r in rows:
                        missing_response=int(r['response_pairs'])<int(r['n']) or not r['mean_observed_response_delta']
                        censored_not_worse=(int(r['response_censored_events'])<=
                                            int(base[int(r['repeat'])]['response_censored_events']))
                        if (not missing_response and censored_not_worse and
                            float(r['mean_reward_delta'])>=reward_min and
                            float(r['mean_observed_response_delta'])<=response_max and
                            float(r['mean_exposure_delta'])<=exposure_max and
                            int(r['deployment_failures'])==0):passes+=1
                    grid.append(dict(red=red,horizon=horizon,budget=budget,arm=arm,
                                     reward_gain_min=reward_min,response_delay_increase_max=response_max,
                                     exposure_increase_max=exposure_max,
                                     passing_repeats=passes,total_repeats=n,
                                     interpretation='exploratory research tolerance; not a safety certificate'))
    save(directory/'across_repeats.csv',aggregate_rows)
    save(directory/'acceptance_sensitivity.csv',grid)
    print(json.dumps({'directory':str(directory),'aggregate_rows':len(aggregate_rows),
                      'sensitivity_rows':len(grid),'independent_repeats':sorted({r['independent_repeats'] for r in aggregate_rows})}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory');a=p.parse_args();aggregate(a.directory)
