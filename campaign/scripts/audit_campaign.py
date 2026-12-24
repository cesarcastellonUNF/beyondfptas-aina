import collections,csv,hashlib,json,math,pathlib,statistics,sys
sys.dont_write_bytecode=True
from scipy.stats import t

import argparse
parser=argparse.ArgumentParser(description='Recompute campaign integrity checks and derived tables from archived logs.')
parser.add_argument('--out',type=pathlib.Path,required=True,help='New or empty output directory; original evidence is never overwritten.')
args=parser.parse_args()
package=pathlib.Path(__file__).resolve().parents[1]
root=package/'raw/results_main'
out=args.out.resolve()
if out==package or package in out.parents: parser.error('Use an output directory outside the evidence package.')
if out.exists() and any(out.iterdir()): parser.error('--out must be new or empty')
out.mkdir(parents=True,exist_ok=True)
read=lambda name:[json.loads(x) for x in (root/(name+'.jsonl')).open()]
eps=read('episodes'); plans=read('plans')
protocol=json.loads((root/'protocol.json').read_text())
completion=json.loads((root/'completion.json').read_text())
byid={r['episode_id']:r for r in eps}
assert len(byid)==len(eps)==18400
assert collections.Counter(r['phase'] for r in eps)=={'calibration':400,'evaluation':18000}
ev=[r for r in eps if r['phase']=='evaluation']
cells=collections.defaultdict(list)
for r in ev:cells[r['repeat'],r['red'],r['budget'],r['arm']].append(r)
assert len(cells)==180 and all(len(rs)==100 for rs in cells.values())
assert len({r['seed'] for r in ev})==1000
cal_seeds={r['seed'] for r in eps if r['phase']=='calibration'}
assert not cal_seeds & {r['seed'] for r in ev}
checks={'episode_count':len(eps),'evaluation_episodes':len(ev),'calibration_episodes':400,
        'evaluation_cells':len(cells),'episodes_per_cell':100,'unique_evaluation_initial_seeds':1000,
        'calibration_evaluation_seeds_disjoint':True,'runtime_seconds':completion['seconds'],
        'failed_deployments':sum(len(r['deployment_failures']) for r in eps)}
checks['script_hashes_match']={name:hashlib.sha256(((package/'source')/name).read_bytes()).hexdigest()==h for name,h in protocol['evaluator_sha256'].items()}
assert all(checks['script_hashes_match'].values())
acc=collections.defaultdict(lambda:collections.defaultdict(float));count=0;maxerr=0
for line in (root/'steps.jsonl').open():
    r=json.loads(line);count+=1;a=acc[r['episode_id']]
    a['steps_observed']+=1
    assert r['tick']==a['steps_observed']
    err=abs(r['reward']+r['action_loss']+r['availability_loss']+r['confidentiality_loss'])
    maxerr=max(maxerr,err);assert err<1e-7
    for k in ['reward','action_loss','availability_loss','confidentiality_loss']:a[k]+=r[k]
    a['root_host_steps']+=sum(v==2 and h!='User0' for h,v in r['footholds'].items())
for eid,e in byid.items():
    for k,v in acc[eid].items():assert abs(v-e[k])<1e-7,(eid,k,v,e[k])
assert count==1840000
checks.update(trace_steps=count,reward_decomposition_max_error=maxerr,episode_trace_aggregates_match=True)
eventacc=collections.defaultdict(lambda:collections.Counter());eventcount=0
for line in (root/'events.jsonl').open():
    r=json.loads(line);eventcount+=1;a=eventacc[r['episode_id']];a['compromise_events']+=1
    assert r['host']!='User0'
    for k in ['detection','response','remediation']:
        if r[k+'_delay'] is not None:
            assert r[k+'_delay']==r[k+'_tick']-r['onset'] and r[k+'_delay']>=0
            a[k+'_observed_events']+=1;a[k+'_sum']+=r[k+'_delay']
        else:a[k+'_censored_events']+=1
for eid,e in byid.items():
    a=eventacc[eid];assert a['compromise_events']==e['compromise_events']
    for k in ['detection','response','remediation']:
        for suffix in ['_observed_events','_censored_events']:assert a[k+suffix]==e[k+suffix]
        if a[k+'_observed_events']:assert abs(a[k+'_sum']/a[k+'_observed_events']-e[k+'_mean_observed_delay'])<1e-9
checks.update(event_records=eventcount,event_aggregates_match=True)
sys.path.insert(0,str((package/'source').resolve()))
from planning import Candidate,select
minratio=1.;timing=collections.defaultdict(list);pindex={};exactmatches=0
for p in plans:
    pindex[p['repeat'],p['red'],p['budget'],p['arm'],p['episode']]=p
    if p['arm']=='reactive':continue
    q=p['queue'];assert len(q)==p['cost']<=p['budget'] and len({tuple(v) for v in q})==len(q)
    items=[Candidate(v['id'],v['group'],tuple(tuple(w) for w in v['placements']),v['profit']) for v in p['candidates']]
    chosen=[i for i in items if i.id in p['chosen']]
    assert len({i.group for i in chosen})==len(chosen)
    assert abs(sum(i.profit for i in chosen)-p['profit'])<1e-8
    # Independently enumerate the tiny candidate set to verify the exact objective.
    best=0.
    for mask in range(1<<len(items)):
        ss=[v for j,v in enumerate(items) if mask>>j&1]
        if sum(i.cost for i in ss)<=p['budget'] and len({i.group for i in ss})==len(ss):best=max(best,sum(i.profit for i in ss))
    assert abs(best-p['exact_profit'])<1e-8
    if 'fptas' in p['arm']:
        minratio=min(minratio,p['ratio']);assert p['profit']+1e-8>=.9*best
    timing[p['arm']].append(p['selection_seconds'])
checks.update(plans=len(plans),plan_budgets_uniqueness_exclusion_verified=True,exact_objectives_independently_enumerated=True,minimum_fptas_surrogate_ratio=minratio)
def interval(values):
    m=statistics.mean(values);h=t.ppf(.975,len(values)-1)*statistics.stdev(values)/math.sqrt(len(values))
    return m,m-h,m+h
def save(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary=list(csv.DictReader((root/'summary.csv').open()))
aggregates=[]
for red in ['B_lineAgent','RedMeanderAgent']:
 for budget in [4,8]:
  for arm in protocol['config']['arms']:
   rs=[r for r in ev if r['red']==red and r['budget']==budget and r['arm']==arm]
   d=dict(red=red,budget=budget,arm=arm,episodes=len(rs))
   for metric in ['reward','root_host_steps','restore_attempts','confidentiality_loss','availability_loss','action_loss','impact_attempts','impact_successes','actual_opening_length','response_censored_events','compromise_events']:
    d['mean_'+metric]=statistics.mean(r[metric] for r in rs)
   sums=[r for r in summary if r['red']==red and int(r['budget'])==budget and r['arm']==arm]
   if arm!='reactive':
    for field in ['mean_reward_delta','mean_exposure_delta','mean_observed_response_delta']:
     m,lo,hi=interval([float(r[field]) for r in sums]);d[field]=m;d[field+'_ci95_low']=lo;d[field+'_ci95_high']=hi
    d['preliminary_rule_passing_repeats']=sum(r['preliminary_rule_pass']=='True' for r in sums)
   else:
    for field in ['mean_reward_delta','mean_exposure_delta','mean_observed_response_delta']:
     d[field]=0.;d[field+'_ci95_low']='';d[field+'_ci95_high']=''
    d['preliminary_rule_passing_repeats']=''
   aggregates.append(d)
save('detailed_results.csv',aggregates)
comparisons=[]
for red in ['B_lineAgent','RedMeanderAgent']:
 for budget in [4,8]:
  for other in ['residual_exact','greedy_value','greedy_density','uniform_fptas','adaptive_fptas','nominal_fptas','random']:
   diffs=[];queue_equal=0
   for rep in range(5):
    a={r['episode']:r for r in cells[rep,red,budget,'residual_fptas']};b={r['episode']:r for r in cells[rep,red,budget,other]}
    diffs.append(statistics.mean(a[i]['reward']-b[i]['reward'] for i in a))
    for i in a:queue_equal+=pindex[rep,red,budget,'residual_fptas',i]['queue']==pindex[rep,red,budget,other,i]['queue']
   m,lo,hi=interval(diffs)
   comparisons.append(dict(red=red,budget=budget,comparison='residual_fptas minus '+other,mean_reward_difference=m,ci95_low=lo,ci95_high=hi,identical_ordered_openings_out_of_500=queue_equal))
save('method_comparisons.csv',comparisons)
save('selection_timing.csv',[dict(arm=k,median_microseconds=statistics.median(v)*1e6,mean_microseconds=statistics.mean(v)*1e6,n=len(v)) for k,v in timing.items()])
(out/'integrity_audit.json').write_text(json.dumps(checks,indent=2))
print(json.dumps(checks,indent=2))
print('KEY RESULTS')
for r in aggregates:
 if r['arm'] in ['residual_fptas','adaptive_fptas']:print(r)
print('METHOD COMPARISONS',json.dumps(comparisons,indent=2))
