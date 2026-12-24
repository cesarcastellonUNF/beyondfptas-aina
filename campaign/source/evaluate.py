"""CAGE2 corrected research evaluation. Simulator files are never patched.

Use --repo /path/to/cage-challenge-2. Writes protocol before episodes, then JSONL
traces, CSV episodes and cell summaries. Re-running into an existing nonempty
output directory is rejected. The default is a small engineering pilot.
"""
import argparse
import copy
import csv
import hashlib
import importlib.metadata
import inspect
import json
import math
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

from planning import Candidate, SPECS, price_bundles, select, opening, EventTracker

ARMS = ('reactive', 'residual_fptas', 'residual_exact', 'greedy_value',
        'greedy_density', 'random', 'nominal_fptas', 'uniform_fptas', 'adaptive_fptas')
PREFERRED = {
    'Defender': ['Apache', 'HarakaSMPT', 'Tomcat', 'Vsftpd'],
    'Enterprise0': ['Apache', 'HarakaSMPT', 'Tomcat', 'Vsftpd'],
    'Enterprise1': ['Femitter'], 'Enterprise2': ['Femitter'],
    'Op_Server0': ['Apache', 'HarakaSMPT', 'Tomcat', 'Vsftpd'],
    **{f'Op_Host{i}': ['Apache','HarakaSMPT','Tomcat','Vsftpd'] for i in range(3)},
    'User1': ['Apache','Smss','Svchost','Tomcat'],
    'User2': ['Apache','Femitter','SSHD','Tomcat'],
    'User3': ['SSHD','Vsftpd'], 'User4': ['Vsftpd'],
}


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False)+'\n')


def emit(handle, data):
    handle.write(json.dumps(data, sort_keys=True, allow_nan=False)+'\n')


def mean(values):
    return statistics.mean(values) if values else None


def success_value(value):
    return value is True or str(value).upper() == 'TRUE'


def seed_all(seed):
    random.seed(seed)
    import numpy as np
    np.random.seed(seed % 2**32)


def load_simulator(repo):
    repo = Path(repo).resolve()
    package_root = repo/'CybORG'
    if not (package_root/'CybORG/CybORG.py').exists():
        raise ValueError('--repo must point to the repository containing CybORG/CybORG/CybORG.py')
    sys.path.insert(0, str(package_root))
    from CybORG import CybORG
    from CybORG.Agents import B_lineAgent, RedMeanderAgent, SleepAgent
    from CybORG.Agents.Wrappers import ChallengeWrapper
    global CYBORG, WRAPPER, REDS, SCENARIO
    CYBORG, WRAPPER = CybORG, ChallengeWrapper
    REDS = {'B_lineAgent': B_lineAgent, 'RedMeanderAgent': RedMeanderAgent, 'SleepAgent': SleepAgent}
    SCENARIO = Path(inspect.getfile(CybORG)).parent/'Shared/Scenarios/Scenario2.yaml'
    return repo


class Adapter:
    def __init__(self, red, seed):
        seed_all(seed)
        self.cy = CYBORG(str(SCENARIO), 'sim', agents={'Red': REDS[red]})
        self.env = WRAPPER(env=self.cy, agent_name='Blue')
        self.obs = self.env.reset()
        layer = self.env
        self.actions = self.table = None
        for _ in range(12):
            if layer is None or not hasattr(layer, '__dict__'):
                break
            fields = vars(layer)
            if 'possible_actions' in fields:
                self.enum_wrapper = layer
                self.actions = fields['possible_actions']
            if 'blue_info' in fields:
                self.table = layer
            layer = fields.get('env')
        if self.actions is None or self.table is None:
            raise RuntimeError('could not identify action/table wrappers')
        self.hosts = list(self.table.blue_info)
        if len(self.obs) != 4*len(self.hosts):
            raise AssertionError('unexpected observation encoding')
        self.by = {(type(a).__name__, getattr(a, 'hostname', None)): i
                   for i, a in enumerate(self.actions)}
        self.monitor = self.by['Monitor', None]
        mapping = {'None':0., 'Low':.1, 'Medium':1., 'High':10.}
        scenario = self.cy.environment_controller.scenario
        self.weights = {h: sum(mapping[scenario.get_host(h).get(k, 'Low')]
                              for k in ('ConfidentialityValue','AvailabilityValue')) for h in self.hosts}
        self.last_trace = {}

    def alerts(self):
        # Read only ordinary wrapper output. Do not feed ground truth to policy.
        flags = set()
        for i, host in enumerate(self.hosts):
            bits = tuple(int(x) for x in self.obs[4*i:4*i+4])
            if bits[2:] in ((0,1),(1,1)) or bits[:2] == (1,1):
                flags.add(host)
        return flags-{'User0'}

    def fallback(self):
        flags = self.alerts()
        if not flags:
            return self.monitor
        host = max((h for h in self.hosts if h in flags), key=lambda h:self.weights[h])
        # Missing mapping is an error rather than silent substitution.
        return self.by['Restore', host]

    def true_footholds(self):
        from CybORG.Shared.Enums import OperatingSystemType as OS
        output = {}
        for h, rec in self.cy.get_agent_state('True').items():
            if not isinstance(rec, dict):
                continue
            os_type = rec.get('System info', {}).get('OSType')
            for session in rec.get('Sessions', []):
                if session.get('Agent') != 'Red':
                    continue
                u = session.get('Username')
                privileged = ((u == 'root' and os_type == OS.LINUX) or
                              (u == 'SYSTEM' and os_type == OS.WINDOWS))
                output[h] = max(output.get(h,0), 2 if privileged else 1)
        return output

    def step(self, index):
        self.obs, reward, done, info = self.env.step(index)
        executed = self.cy.get_last_action('Blue')
        raw = self.cy.get_observation('Blue')
        if hasattr(raw, 'data'):
            raw = raw.data
        breakdown = self.cy.get_reward_breakdown('Blue')
        conf = -sum(float(v.confidentiality) for v in breakdown.values())
        avail = -sum(float(v.availability) for v in breakdown.values())
        action_loss = -float(executed.cost)
        if abs(reward + conf + avail + action_loss) > 1e-7:
            raise AssertionError('reward decomposition does not match scalar reward')
        return reward, done, {
            'executed_action': type(executed).__name__,
            'executed_host': getattr(executed,'hostname',None),
            'success': success_value(raw.get('success')),
            'success_raw': str(raw.get('success')),
            'confidentiality_loss': conf, 'availability_loss': avail,
            'action_loss': action_loss,
            'host_losses': {h: -(float(v.confidentiality)+float(v.availability))
                            for h,v in breakdown.items()},
        }


def listening_ports(host):
    return {connection['local_port'] for p in host.processes
            for connection in p.connections if 'remote_port' not in connection}


def probe_catalog(seed=901):
    """Probe successive distinct placements on deep copies of initial state.

    A successful action must add a decoy process without binding an already
    occupied port. This explicitly rejects the supplied Vsftpd port mismatch
    when it collides. No original simulator file is altered.
    """
    py_state = random.getstate()
    import numpy as np
    np_state = np.random.get_state()
    adapter = Adapter('SleepAgent', seed)
    base = adapter.cy.environment_controller.state
    catalog, attempts = {}, []
    try:
        for host in adapter.hosts:
            if host == 'User0':
                continue
            state = copy.deepcopy(base)
            available = [name for name,h in adapter.by if h==host and name.startswith('Decoy')]
            preferred = ['Decoy'+d for d in PREFERRED.get(host, [])]
            names = list(dict.fromkeys(preferred + sorted(available)))
            catalog[host] = []
            for name in names:
                if (name,host) not in adapter.by:
                    continue
                trial = copy.deepcopy(state)
                before_ports = listening_ports(trial.hosts[host])
                before_pids = {p.pid for p in trial.hosts[host].processes}
                action = copy.deepcopy(adapter.actions[adapter.by[name,host]])
                result = action.sim_execute(trial)
                new_procs = [p for p in trial.hosts[host].processes if p.pid not in before_pids]
                new_ports = {c['local_port'] for p in new_procs for c in p.connections
                             if 'remote_port' not in c}
                collision = bool(new_ports & before_ports)
                accepted = success_value(result.data['success']) and bool(new_procs) and not collision
                attempts.append(dict(host=host, action=name, reported_success=str(result.data['success']),
                                     new_ports=sorted(new_ports), port_collision=collision, accepted=accepted))
                if accepted:
                    state = trial; catalog[host].append(name)
        return catalog, attempts, adapter.weights
    finally:
        random.setstate(py_state); np.random.set_state(np_state)


def episode(red, seed, steps, queue, identifiers, budget, trace_handle=None, event_handle=None):
    adapter = Adapter(red, seed)
    start_root = adapter.true_footholds()
    if set(start_root)-{'User0'}:
        raise AssertionError('unexpected initial compromise outside excluded User0')
    if len(queue)>budget or len(set(queue))!=len(queue):
        raise AssertionError('opening violates budget or contains duplicate actions')
    indices = [adapter.by[p] for p in queue]  # Fail on an unmapped action.
    tracker = EventTracker()
    host_losses = {h:0. for h in adapter.hosts}
    totals = dict(reward=0., confidentiality_loss=0., availability_loss=0., action_loss=0.,
                  restore_attempts=0, clean_host_restore_attempts=0,
                  root_host_steps=0, impact_attempts=0, impact_successes=0,
                  deployment_attempts=0, deployment_successes=0)
    deployment_failures=[]
    trace_id = identifiers['episode_id']
    for tick in range(1,steps+1):
        before = adapter.true_footholds()
        index = indices[tick-1] if tick<=len(indices) else adapter.fallback()
        requested = adapter.actions[index]
        name,host = type(requested).__name__,getattr(requested,'hostname',None)
        if name=='Restore':
            totals['restore_attempts']+=1
            totals['clean_host_restore_attempts']+=int(host not in before)
        reward, done, data=adapter.step(index)
        after=adapter.true_footholds()
        totals['reward']+=reward
        for field in ('confidentiality_loss','availability_loss','action_loss'):
            totals[field]+=data[field]
        totals['root_host_steps']+=sum(level==2 and h!='User0' for h,level in after.items())
        if name.startswith('Decoy'):
            totals['deployment_attempts']+=1
            totals['deployment_successes']+=int(data['success'])
            if not data['success']:
                deployment_failures.append(dict(tick=tick, action=name, host=host))
        red_action=adapter.cy.get_last_action('Red')
        if type(red_action).__name__=='Impact':
            totals['impact_attempts']+=1
            raw=adapter.cy.get_observation('Red')
            if hasattr(raw,'data'):raw=raw.data
            totals['impact_successes']+=int(success_value(raw.get('success')))
        alerts=adapter.alerts()
        tracker.advance(tick,after,alerts,name,host,data['success'])
        for h,value in data['host_losses'].items():host_losses[h]+=value
        if trace_handle is not None:
            emit(trace_handle,dict(episode_id=trace_id,tick=tick,
                                  phase='opening' if tick<=len(indices) else 'reactive',
                                  requested_action=name,requested_host=host,action_index=index,
                                  reward=reward,footholds=after,alerts=sorted(alerts),
                                  red_action=str(red_action),**data))
        if done:break
    events=tracker.finish(tick)
    for event in events:
        if event_handle is not None:emit(event_handle,dict(episode_id=trace_id,**event))
    summary=dict(**identifiers,**totals,seed=seed,steps_observed=tick,
                 actual_opening_length=len(indices),compromise_events=len(events),
                 unresolved_at_horizon=sum(e['end_tick'] is None for e in events),
                 false_alert_host_steps=tracker.false_alert_host_steps,
                 deployment_failures=deployment_failures,host_losses=host_losses)
    for metric in ('detection','response','remediation'):
        vals=[e[metric+'_delay'] for e in events if e[metric+'_delay'] is not None]
        summary[metric+'_observed_events']=len(vals)
        summary[metric+'_censored_events']=len(events)-len(vals)
        summary[metric+'_mean_observed_delay']=mean(vals)
        # Include events with >=2 followup or an observed event within 2.
        eligible=[e for e in events if e['followup']>=2 or
                  (e[metric+'_delay'] is not None and e[metric+'_delay']<=2)]
        summary[metric+'_within2_eligible_events']=len(eligible)
        summary[metric+'_within2_events']=sum(e[metric+'_delay'] is not None and e[metric+'_delay']<=2
                                            for e in eligible)
    return summary


def build_plan(arm,catalog,losses,weights,budget,q,epsilon,seed):
    if arm=='reactive':return [],dict(chosen=[],cost=0,profit=0.,selection_seconds=0.)
    values=weights if arm=='nominal_fptas' else {h:1. for h in weights} if arm=='uniform_fptas' else losses
    items=price_bundles(catalog,values,q)
    method={'residual_exact':'exact','greedy_value':'greedy_value','greedy_density':'greedy_density',
            'random':'random'}.get(arm,'fptas')
    t0=time.perf_counter();selected=select(items,budget,method,epsilon,random.Random(seed))
    elapsed=time.perf_counter()-t0
    queue=opening(selected,weights)
    # Exact verification is measured separately, outside selection timing.
    exact=select(items,budget,'exact',epsilon)
    profit=sum(i.profit for i in selected);opt=sum(i.profit for i in exact)
    if method=='fptas' and profit+1e-9<(1-epsilon)*opt:
        raise AssertionError('conditional surrogate approximation contract failed')
    audit=dict(chosen=[i.id for i in selected],cost=len(queue),profit=profit,
               exact_profit=opt,ratio=profit/opt if opt else 1.,
               selection_seconds=elapsed,epsilon=epsilon,q=q,
               values=values,queue=queue,
               candidates=[dict(id=i.id,group=i.group,cost=i.cost,profit=i.profit,
                                placements=i.placements) for i in items])
    return queue,audit


def save_csv(path,rows):
    if not rows:return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with Path(path).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for row in rows:
            writer.writerow({k:json.dumps(v,sort_keys=True) if isinstance(v,(dict,list,tuple)) else v
                             for k,v in row.items()})


def summarize(rows,args):
    grouped={}
    for r in rows:
        if r['phase']=='evaluation':
            grouped.setdefault((r['repeat'],r['red'],r['horizon'],r['budget'],r['arm']),[]).append(r)
    summaries=[]
    for key,cell in grouped.items():
        repeat,red,horizon,budget,arm=key
        base=grouped[repeat,red,horizon,budget,'reactive']
        base_by_seed={r['seed']:r for r in base}
        differences=[r['reward']-base_by_seed[r['seed']]['reward'] for r in cell]
        exposure=[r['root_host_steps']-base_by_seed[r['seed']]['root_host_steps'] for r in cell]
        # Delay is episode-level observed-event mean: report missing episodes,
        # and do not impute censored events. Interpret with censoring counts.
        delay_pairs=[r['response_mean_observed_delay']-base_by_seed[r['seed']]['response_mean_observed_delay']
                     for r in cell if r['response_mean_observed_delay'] is not None
                     and base_by_seed[r['seed']]['response_mean_observed_delay'] is not None]
        d=mean(differences);delay=mean(delay_pairs);exp=mean(exposure)
        accepted=(arm!='reactive' and d>=args.min_reward_gain and exp<=args.max_exposure_increase
                  and delay is not None and len(delay_pairs)==len(cell)
                  and delay<=args.max_response_delay and
                  sum(r['response_censored_events'] for r in cell)<=sum(r['response_censored_events'] for r in base)
                  and not any(r['deployment_failures'] for r in cell))
        summaries.append(dict(repeat=repeat,red=red,horizon=horizon,budget=budget,arm=arm,n=len(cell),
                              mean_reward=mean([r['reward'] for r in cell]),
                              mean_reward_delta=d,mean_exposure_delta=exp,
                              mean_observed_response_delta=delay,response_pairs=len(delay_pairs),
                              response_censored_events=sum(r['response_censored_events'] for r in cell),
                              mean_opening_length=mean([r['actual_opening_length'] for r in cell]),
                              deployment_failures=sum(len(r['deployment_failures']) for r in cell),
                              preliminary_rule_pass=accepted))
    return summaries


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',required=True);p.add_argument('--out',required=True)
    p.add_argument('--episodes',type=int,default=3);p.add_argument('--calibration',type=int,default=3)
    p.add_argument('--repeats',type=int,default=1);p.add_argument('--steps',type=int,nargs='+',default=[30])
    p.add_argument('--budgets',type=int,nargs='+',default=[4,8])
    p.add_argument('--reds',nargs='+',choices=['B_lineAgent','RedMeanderAgent','SleepAgent'],
                   default=['B_lineAgent','RedMeanderAgent'])
    p.add_argument('--arms',nargs='+',choices=ARMS,default=list(ARMS))
    p.add_argument('--seed',type=int,default=27001);p.add_argument('--q',type=float,default=.4)
    p.add_argument('--epsilon',type=float,default=.1);p.add_argument('--trace',action='store_true')
    p.add_argument('--label',default='engineering-pilot')
    p.add_argument('--min-reward-gain',type=float,default=0.)
    p.add_argument('--max-exposure-increase',type=float,default=0.)
    p.add_argument('--max-response-delay',type=float,default=1.)
    args=p.parse_args()
    if args.episodes<1 or args.calibration<1 or args.repeats<1 or min(args.steps)<1 or min(args.budgets)<0:
        p.error('positive counts/horizons and nonnegative budgets required')
    if 'reactive' not in args.arms:p.error('include reactive for matched comparisons')
    select([],0,epsilon=args.epsilon);price_bundles({}, {}, args.q)
    out=Path(args.out).resolve()
    if out.exists() and any(out.iterdir()):p.error('output directory must be new or empty')
    out.mkdir(parents=True,exist_ok=True)
    repo=load_simulator(args.repo)
    def git(*command):
        result=subprocess.run(['git','-C',str(repo),*command],text=True,capture_output=True)
        return result.stdout.strip() if result.returncode==0 else None
    source_hashes={str(f.relative_to(repo)):hashlib.sha256(f.read_bytes()).hexdigest()
                   for f in sorted((repo/'CybORG/CybORG').rglob('*'))
                   if f.is_file() and f.suffix in ('.py','.yaml','.txt') and '__pycache__' not in f.parts}
    packages={}
    for name in ['numpy','gym','PyYAML','prettytable','paramiko','scipy','docutils']:
        try:packages[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:packages[name]=None
    protocol=dict(config=vars(args),python=sys.version,python_hash_seed=os.environ.get('PYTHONHASHSEED'),packages=packages,git_commit=git('rev-parse','HEAD'),
                  tracked_python_diff=git('diff','--','*.py'),simulator_source_sha256=source_hashes,
                  evaluator_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest()
                                    for f in Path(__file__).parent.glob('*.py')},
                  seed_scheme='eval=seed+repeat*100000+red_index*10000+horizon_index*1000+episode; calibration=eval_base+5000000+episode',
                  caveats=['Corrected multiple-choice variant; not the original manuscript implementation.',
                           'Same initial seeds do not force identical adversary paths after policies diverge.',
                           'Research tolerances are not an established operational SLA.',
                           'Simulator source is unmodified; successive port-colliding decoys rejected in probing.'])
    write_json(out/'protocol.json',protocol)  # Before any pilot/evaluation outcome.
    started=time.perf_counter();catalog,probes,weights=probe_catalog()
    write_json(out/'compatibility_probe.json',dict(catalog=catalog,attempts=probes,host_weights=weights))
    rows=[]
    with (out/'steps.jsonl').open('w') as trace,(out/'events.jsonl').open('w') as events,\
         (out/'plans.jsonl').open('w') as plans,(out/'episodes.jsonl').open('w') as episodes_file:
        for rep in range(args.repeats):
            for ri,red in enumerate(args.reds):
                for hi,horizon in enumerate(args.steps):
                    base_seed=args.seed+rep*100000+ri*10000+hi*1000
                    losses={h:0. for h in weights}
                    for ei in range(args.calibration):
                        ids=dict(episode_id=f'cal-r{rep}-{red}-t{horizon}-e{ei}',phase='calibration',
                                 repeat=rep,red=red,horizon=horizon,budget=0,arm='reactive',episode=ei)
                        result=episode(red,base_seed+5000000+ei,horizon,[],ids,0,
                                       trace if args.trace else None,events)
                        for h in losses:losses[h]+=result['host_losses'][h]/args.calibration
                        rows.append(result);emit(episodes_file,result)
                    write_json(out/f'calibration-r{rep}-{red}-t{horizon}.json',losses)
                    for budget in args.budgets:
                        for arm in args.arms:
                            adaptive={h:1. for h in weights}
                            for ei in range(args.episodes):
                                seed=base_seed+ei
                                queue,audit=build_plan(arm,catalog,adaptive if arm=='adaptive_fptas' else losses,
                                                       weights,budget,args.q,args.epsilon,seed+9000000)
                                ids=dict(episode_id=f'r{rep}-{red}-t{horizon}-c{budget}-{arm}-e{ei}',
                                         phase='evaluation',repeat=rep,red=red,horizon=horizon,
                                         budget=budget,arm=arm,episode=ei)
                                emit(plans,dict(**ids,**audit))
                                result=episode(red,seed,horizon,queue,ids,budget,
                                               trace if args.trace else None,events)
                                if arm=='adaptive_fptas':
                                    for h in adaptive:
                                        adaptive[h]+=(result['host_losses'][h]-adaptive[h])/(ei+1)
                                rows.append(result);emit(episodes_file,result)
                            episodes_file.flush();plans.flush();events.flush();trace.flush()
                            print(f'repeat={rep} red={red} T={horizon} C={budget} arm={arm} complete',flush=True)
    save_csv(out/'episodes.csv',rows)
    summary=summarize(rows,args);save_csv(out/'summary.csv',summary)
    write_json(out/'completion.json',dict(seconds=time.perf_counter()-started,episode_count=len(rows),
                                        failed_deployments=sum(len(r['deployment_failures']) for r in rows)))
    print(json.dumps(dict(out=str(out),seconds=time.perf_counter()-started,episodes=len(rows))))


if __name__=='__main__':main()
