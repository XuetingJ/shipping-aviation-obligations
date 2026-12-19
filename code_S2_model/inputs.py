"""Recover the numerical perimeter of the published LP from the frozen reports."""
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

REGIONS = 'AFR CPA EUR FSU LAM MEA NAM PAO PAS SAS'.split()
AIR = 'p_air_short p_air_medium p_air_long f_air'.split()
SHIP = 'f_container f_cargo_bulk f_oiltanker f_gastanker f_cargo_short f_othership'.split()
GRADES = ['bio1','bio2','bio3']
BASE = Path(__file__).resolve().parent
FILES = json.loads((BASE/'sources.json').read_text(encoding='utf-8'))

def check(ok, message):
    if not ok:
        raise ValueError(message)

def build(path):
    # Use the archive's CSV parser for the bounds. Only the reference sector
    # totals were accumulated in CSV order by the original design script.
    import pandas as pd
    for f, sha in FILES.items():
        check(hashlib.sha256((path / f).read_bytes()).hexdigest() == sha, f'Unexpected source file: {f}')
    tf = path/'report_transport_energy_2050.csv'
    t = pd.read_csv(tf).set_index(['reg','trsp_mode','trsp_fuel','engine_type']).value
    c = pd.read_csv(path/'report_en_conv_2050.csv').set_index(['reg','en_in','en_out','type']).value
    tiers = pd.read_csv(path/'tier_ramp_screen.csv').set_index(['region','grade'])
    b = pd.read_csv(path/'regional_resource_interface.csv').set_index('region').actual_tier_to_bio
    data = {'aviation':0.,'shipping':0.,'region':{}}
    road = dict.fromkeys(REGIONS,0.)
    with tf.open(encoding='utf-8-sig') as fh:
        for row in csv.DictReader(fh):
            if row['trsp_fuel'] != 'petro' or row['t'] != '2050':
                continue
            mode, val = row['trsp_mode'], float(row['value'])
            if mode in AIR:
                data['aviation'] += val
            if mode in SHIP:
                data['shipping'] += val
            if mode == 'f_road':
                road[row['reg']] += val
    for r in REGIONS:
        def fuel(mode, name):
            return float(t[r,mode,name,'0'])
        def flow(src,dst):
            return float(c[r,src,dst,'0'])
        def margin(h):
            gases = sum(fuel(h,'ship_'+k) for k in ('LCH4','LH2','CH2','NH3'))
            return fuel(h,'petro') + fuel(h,'ship_MeOH') - 0.05*gases
        caps=[]
        for g in GRADES:
            row = tiers.loc[(r,g)]
            cap = float(row.conditional_combined_upper_bound_EJyr)
            derived = min(row['2050_annual_potential_EJyr'],row.source_2040_supply_EJyr*1.1**10+4)
            check(abs(cap-derived)<1e-12, f'Grade cap {r}, {g}')
            caps.append(cap)
        check(abs(sum(flow(g,'bio') for g in GRADES)-b[r])<1e-12, 'Regional baseline')
        data['region'][r] = dict(B0=float(b[r]),s=caps,b=flow('bio','ship_MeOH'),q=flow('oil','petro'),
            rho=[flow('oil'+str(i),'oil') for i in (1,2,3)],a=[fuel(k,'petro') for k in AIR],
            u=[fuel(k,'ship_MeOH') for k in SHIP],petro=[fuel(k,'petro') for k in SHIP],
            pilot=[margin(k) for k in SHIP],road=road[r])
    return data

def canonical(data):
    return json.dumps(data,sort_keys=True,indent=2,allow_nan=False).encode('utf-8')+b'\n'

def read(source):
    if source.is_dir():
        data=build(source)
    elif source.suffix.lower()=='.zip':
        with ZipFile(source) as z:
            data=json.loads(z.read('regional_inputs.json'))
    else:
        data=json.loads(source.read_bytes())
    sha=hashlib.sha256(canonical(data)).hexdigest()
    check(sha==(BASE/'inputs.sha256').read_text().split()[0], 'Regional input digest mismatch')
    return data
