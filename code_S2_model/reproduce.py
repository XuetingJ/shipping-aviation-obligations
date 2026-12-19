"""Run the study and match the reported results. Run with --help for options."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
for env in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[env]='1'
import numpy as np
import scipy
from inputs import read, BASE, canonical, check
from compare import analytical, compare, headline
from experiments import study, near
from solver import Solver
from model import Model

def write(file,rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with file.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def dump(file,data):
    file.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def verify_files():
    for line in (BASE/'SHA256SUMS').read_text().splitlines():
        sha,name=line.split('  ',1)
        check(hashlib.sha256((BASE/name).read_bytes()).hexdigest()==sha,
              'Package file changed: '+name)

def export(full,source,out):
    if not __debug__:
        raise RuntimeError('Use standard Python without -O. The archive checker uses assertions.')
    verify_files()
    data=read(source) if full else None
    out.mkdir(parents=True,exist_ok=True)
    check(not any(out.iterdir()),'Output folder must be empty. Use --out with a new folder name.')
    analytical_results=analytical()
    summary={'mode':'regional' if full else 'aggregate only',
        'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__}
    if full:
        if source.is_dir():
            (out/'regional_inputs.json').write_bytes(canonical(data))
        engine=Solver()
        z=study(data,engine)
        for k,expected in analytical_results['main'].items():
            if k=='G2':
                continue
            actual=z['ends'][1] if k=='F2' else z['main'][k]
            for field,value in expected.items():
                near(actual[field],value,k+' '+field,1e-7 if field in ('rA','rS','R') else 1e-8)
        for name in ['detail','legacy','changes','utility']:
            summary[name]=z[name]
        write(out/'solver_log.csv',engine.logs)
        params=Model(data,outlet='diversion')
        write(out/'columns.csv',[dict(index=i,variable=k,region=r,mode_or_grade=t)
                                 for i,(k,r,t) in enumerate(params.v)])
        np.savez_compressed(out/'primal.npz',**engine.solutions)
        np.savez_compressed(out/'dual.npz',**engine.duals)
        good=[row for row in engine.logs if row['status']==0]
        check(all(r['status'] in (0,2) for r in engine.logs),'Nonfinal solver status')
        summary.update(matrix_digests_matched=10,solve_calls=len(engine.logs),optimal=len(good),
                       infeasible=len(engine.logs)-len(good),
                       maxima={key:max(row[key] for row in good) for key in ('objective_gap',
                       'energy_eq_EJ','energy_ub_EJ','proxy_ub_Mt','identity_Mt','bounds_EJ',
                       'dual_sign','stationarity','complementarity')})
        write(out/'regional_AS.csv',[dict(region=k[0],metric=k[1],minimum=v[0],maximum=v[1])
                                     for k,v in z['regional'].items()])
    else:
        z=analytical_results
        summary['solve_calls']=0
    summary['results']=headline(z)
    bench=[]
    for k,row in z['main'].items():
        if k=='F2':
            row=z['ends'][1]
        bench.append(dict(case=k,status=('optimum' if full else 'aggregate equality') if row else
                          'infeasible',**{col:value for col,value in (row or {}).items()
                                          if col not in ('dual','objective')}))
    write(out/'benchmark.csv',bench)
    checks=compare(z,data)
    write(out/'comparisons.csv',checks)
    failed=[row for row in checks if not row['passed']]
    summary['checks']=len(checks)
    summary['failures']=len(failed)
    summary['status']='FAIL' if failed else 'PASS'
    dump(out/'summary.json',summary)
    print(summary['status'],summary['mode'],len(checks)-len(failed),'/',len(checks),'comparisons.',
          summary['solve_calls'],'LP calls. See',out)
    if failed:
        raise SystemExit('Review comparisons.csv. At least one value differs.')
    if not full:
        print('Regional feasibility, certificates and regional ranges were not tested in this mode.')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument('--aggregate',action='store_true',help='Analytical checks only. No optimization.')
    mode.add_argument('--inputs',type=Path,help='Regional JSON, data ZIP or folder of four source CSVs.')
    ap.add_argument('--out',type=Path,help='New or empty directory for results.')
    args=ap.parse_args()
    source=args.inputs
    if not args.aggregate and source is None:
        for p in [BASE/'regional_inputs.json',BASE/'regional_inputs.zip',
                  BASE.parent/'regional_inputs.zip']:
            if p.is_file():
                source=p
                break
        if source is None:
            ap.error('Regional inputs missing. Supply --inputs FILE or run --aggregate for formula checks only.')
    out=args.out or Path('results_aggregate' if args.aggregate else 'results_regional')
    export(not args.aggregate,source,out)

if __name__=='__main__':
    main()
