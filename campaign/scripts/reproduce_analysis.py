"""Recompute archived tables and full-log assertions; requires SciPy, no simulator."""
from pathlib import Path
import argparse,csv,json,math,shutil,statistics,subprocess,sys
from scipy.stats import t
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
out=a.out.resolve()
if out==root or root in out.parents:p.error('Use an output directory outside the evidence package.')
if out.exists() and any(out.iterdir()):p.error('--out must be new or empty')
out.mkdir(parents=True,exist_ok=True)
r=subprocess.run([sys.executable,'-B',str(root/'scripts/audit_campaign.py'),'--out',str(out/'full_audit')],capture_output=True,text=True)
(out/'full_audit_stdout.txt').write_text(r.stdout);(out/'full_audit_stderr.txt').write_text(r.stderr)
if r.returncode:print(r.stderr,file=sys.stderr);sys.exit(r.returncode)
shutil.copyfile(root/'raw/results_main/summary.csv',out/'summary.csv')
r=subprocess.run([sys.executable,'-B',str(root/'source/analyze.py'),str(out)],capture_output=True,text=True)
(out/'aggregation_stdout.txt').write_text(r.stdout)
if r.returncode:print(r.stderr,file=sys.stderr);sys.exit(r.returncode)
def compare_csv(actual,expected):
 with actual.open() as f:aa=list(csv.DictReader(f))
 with expected.open() as f:bb=list(csv.DictReader(f))
 assert len(aa)==len(bb),(actual,len(aa),len(bb))
 for i,(x,y) in enumerate(zip(aa,bb)):
  assert x.keys()==y.keys(),(actual,'columns')
  for k in x:
   if x[k]==y[k]:continue
   try:good=math.isclose(float(x[k]),float(y[k]),rel_tol=1e-10,abs_tol=1e-10)
   except ValueError:good=False
   assert good,(actual,i,k,x[k],y[k])
 return {'rows':len(aa),'matches_archived_values':True,'numeric_tolerance':1e-10}
checks={}
for name in ['detailed_results.csv','method_comparisons.csv','selection_timing.csv']:
 checks[name]=compare_csv(out/'full_audit'/name,root/'analysis'/name)
for name in ['across_repeats.csv','acceptance_sensitivity.csv']:
 checks[name]=compare_csv(out/name,root/'analysis'/name)
expected=json.loads((root/'analysis/integrity_audit.json').read_text());actual=json.loads((out/'full_audit/integrity_audit.json').read_text())
assert expected==actual
checks['integrity_audit.json']={'matches_archived_values':True,'checks':actual}
# Resolve the comparator ambiguity identified in latest manuscript Section 6.4.
rows=list(csv.DictReader((out/'summary.csv').open()))
def values(arm):return {int(r['repeat']):float(r['mean_exposure_delta']) for r in rows if r['red']=='RedMeanderAgent' and int(r['budget'])==4 and r['arm']==arm}
u,f=values('uniform_fptas'),values('residual_fptas');d=[u[i]-f[i] for i in sorted(u)]
m=statistics.mean(d);half=t.ppf(.975,len(d)-1)*statistics.stdev(d)/math.sqrt(len(d))
checks['uniform_minus_frozen_exposure_Meander_C4']={'repeat_level_differences':d,'mean':m,'ci95_low':m-half,'ci95_high':m+half,'units':'root-host-turns per episode','note':'5.82 [0.08,11.56] is uniform minus reactive; direct uniform minus frozen is 15.64 [10.61,20.67].'}
(out/'verification_report.json').write_text(json.dumps(checks,indent=2)+'\n')
print(json.dumps(checks,indent=2))
