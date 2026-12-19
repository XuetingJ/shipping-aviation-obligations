"""Optional replay of the original four-arm scripts with rebuilt matrices."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import numpy as np
from inputs import BASE, REGIONS, check, read
from model import Model, T, B0
from archive.cases import make_case
from archive.validate_independent import validate_case, mutation_tests
from solver import fingerprint

def lists(z):
    return {k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in z.items()}

def validate(model):
    ds={name:lists(model.case(name)) for name in ['C','A','S','AS']}
    cases={}
    for name in ['C1','G1','F1','C2','G2','F2']:
        case=make_case(ds,name)
        validate_case(ds,case,name)
        built=model.case(name)
        check(fingerprint({k:case[k] for k in built})==fingerprint(built),'Policy mismatch '+name)
        cases[name]=case
    mutations=mutation_tests(ds,cases)
    check(all(mutations.values()),'Validator accepted an altered model')
    return ds,mutations

def replay(source,out):
    from reproduce import dump,verify_files
    verify_files()
    check(__debug__,'Run without -O')
    data=read(source)
    ds,mutations=validate(Model(data))
    out.mkdir(parents=True,exist_ok=True)
    check(not any(out.iterdir()),'Use a new output directory for the archive replay')
    dump(out/'matched_lp_inputs.json',ds)
    dump(out/'design_audit.json',{'regions':REGIONS,
         'calibration_only':{'target_R_Mtyr':T,'reference_biomass_EJyr':B0}})
    # run_pilot hashes this execution descriptor. The design is encoded in ds.
    dump(out/'protocol.json',{'description':'Re-execution of the four exact-target arms',
         'arms':list(ds),'target':T,'tolerances':[1e-8,1e-9]})
    sub=out/'pilot'
    sub.mkdir()
    target=sub/'run_pilot.py'
    shutil.copyfile(BASE/'archive/run_pilot.py',target)
    for stage in ('main','ranges'):
        with (out/(stage+'.log')).open('wb') as log:
            subprocess.run([sys.executable,str(target),'--stage',stage],stdout=log,
                           check=True,env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})
    import json
    hashes=json.loads((BASE/'archive/outputs.json').read_text())
    matched={name:hashlib.sha256((sub/name).read_bytes()).hexdigest()==sha for name,sha in hashes.items()}
    with (sub/'alternative_optimum_ranges.csv').open() as f:
        check(len(list(csv.DictReader(f)))==560,'Unexpected range count')
    dump(out/'comparison.json',dict(exact_csv_match=matched,mutation_tests=mutations))
    print('Historical CSV byte matches',sum(matched.values()),'of',len(matched))
    if not all(matched.values()):
        raise SystemExit('Byte-level difference. Review comparison.json and use reproduce.py for tolerance tests.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=Path('replay_results'))
    args=parser.parse_args()
    replay(args.inputs,args.out)
