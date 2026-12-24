"""Recompute the supplied notebook's static example without a notebook server."""
from pathlib import Path
import math,itertools,json
root=Path(__file__).resolve().parents[1]
n=json.loads((root/'notebook/BBAG_CODE_v1.ipynb').read_text())
ns={'math':math,'itertools':itertools,'json':json}
# Execute definitions/data only; omit notebook display imports and plotting call.
for i in [4,5,7,9]:exec(compile(''.join(n['cells'][i]['source']),f'notebook-cell-{i}','exec'),ns)
controls=ns['controls'];result={}
for label,fn in [('fptas','fptas_bbag'),('exact','exact_bruteforce')]:
 r=ns[fn](controls,10.0,0.1) if label=='fptas' else ns[fn](controls,10.0)
 ids=[controls[i]['id'] for i in r['chosen']]
 assert ids==['u1','u2'] and r['true_cost']==9.0
 assert math.isclose(r['true_profit'],0.5083224935478721,abs_tol=1e-12)
 result[label]={'chosen':ids,'cost':r['true_cost'],'profit':r['true_profit']}
print(json.dumps({'budget':10,'epsilon':0.1,'results':result,'scope':'Static notebook example; distinct from grouped CybORG planner.'},indent=2))
