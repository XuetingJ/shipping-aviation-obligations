"""Execute only the frozen one-target four-arm diagnostic and specified checks.

No GAMS, empirical policy calibration, or parameter sweep is used.
"""
from pathlib import Path
import argparse, csv, gzip, hashlib, json, sys, time
import numpy as np
import scipy
from scipy.optimize import linprog

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
ARMS=['C','A','S','AS']
INPUT=json.loads((ROOT/'matched_lp_inputs.json').read_text())
AUDIT=json.loads((ROOT/'design_audit.json').read_text())
CAL=AUDIT['calibration_only']
V=INPUT['C']['variables']
N=len(V)
E=np.asarray(INPUT['C']['objective_E'])
B=np.asarray(INPUT['C']['objective_B'])
R=np.asarray(INPUT['C']['counted_reduction_vector'])
RA=np.asarray(INPUT['C']['rA']); RS=np.asarray(INPUT['C']['rS']); H=np.asarray(INPUT['C']['auxiliary_emissions_penalty'])
COUNTER=0
OPTIONS={'primal_feasibility_tolerance':1e-10,'dual_feasibility_tolerance':1e-10,'presolve':True}

def write_csv(name,rows):
    with (OUT/name).open('w',newline='') as stream:
        wr=csv.DictWriter(stream,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)

def vector(kind,region=None):
    return np.asarray([float(v[0]==kind and (region is None or v[1]==region)) for v in V])

def matrices(arm,domain=False,capE=None,capB=None,bandB=None):
    d=INPUT[arm]
    q=np.asarray(d['A_eq']); bq=np.asarray(d['b_eq'])
    a=np.asarray(d['A_ub']); ba=np.asarray(d['b_ub'])
    if domain:q=q[:-1];bq=bq[:-1]
    if capE is not None:a=np.vstack([a,E]);ba=np.r_[ba,capE]
    if capB is not None:a=np.vstack([a,B]);ba=np.r_[ba,capB]
    if bandB is not None:
        opt,tol=bandB;a=np.vstack([a,B,-B]);ba=np.r_[ba,opt+tol,-opt+tol]
    return q,bq,a,ba,d['bounds']

def solve(arm,label,c,domain=False,capE=None,capB=None,bandB=None,metadata=None):
    global COUNTER
    COUNTER+=1
    c=np.asarray(c,dtype=float)
    q,bq,a,ba,bounds=matrices(arm,domain,capE,capB,bandB)
    qs=np.maximum(1,np.maximum(np.max(np.abs(q),axis=1),np.abs(bq)))
    ass=np.maximum(1,np.maximum(np.max(np.abs(a),axis=1),np.abs(ba)))
    qq=q/qs[:,None];rr=bq/qs;aa=a/ass[:,None];bb=ba/ass
    result=linprog(c,A_eq=qq,b_eq=rr,A_ub=aa,b_ub=bb,bounds=bounds,method='highs-ds',options=OPTIONS)
    record={'arm':arm,'label':label,'domain':domain,'capE':capE,'capB':capB,'bandB':bandB,
            'status':int(result.status),'message':result.message,'objective_vector':c.tolist(),
            'metadata':metadata or {}}
    if result.success:
        x=result.x
        y=result.eqlin.marginals;z=result.ineqlin.marginals
        lo=result.lower.marginals;up=result.upper.marginals
        dual=float(rr@y+bb@z)
        bound_violation=0.
        for i,(lower,upper) in enumerate(bounds):
            if lower is not None:dual+=lo[i]*lower;bound_violation=max(bound_violation,lower-x[i])
            if upper is not None:dual+=up[i]*upper;bound_violation=max(bound_violation,x[i]-upper)
        eq=np.abs(q@x-bq);ineq=np.maximum(0.,a@x-ba)
        # First130 equality rows and first60 inequality rows are source energy rows.
        energy=max(float(np.max(eq[:130])),float(np.max(ineq[:60])),bound_violation)
        if len(ineq)>len(INPUT[arm]['A_ub']):
            energy=max(energy,float(np.max(ineq[len(INPUT[arm]['A_ub']):])))
        ghg=max(0. if domain else float(eq[-1]),float(np.max(ineq[60:len(INPUT[arm]['A_ub'])])))
        gap=abs(float(result.fun)-dual)
        stationarity=float(np.max(np.abs(c-qq.T@y-aa.T@z-lo-up)))
        identity=abs(float(R@x-(RA@x+RS@x-H@x)))
        assert energy<=1e-8,(label,arm,'energy',energy)
        assert ghg<=1e-6,(label,arm,'emissions',ghg)
        assert gap<=1e-8*max(1.,abs(result.fun)),(label,arm,'gap',gap)
        assert identity<=1e-7,(label,arm,'identity',identity)
        record.update(objective=float(result.fun),dual=float(dual),x=x.tolist(),
                      eq_marginals=y.tolist(),ub_marginals=z.tolist(),lower_marginals=lo.tolist(),upper_marginals=up.tolist(),
                      checks={'energy_max_residual_EJ':energy,'emissions_max_residual_Mt':ghg,
                              'objective_dual_gap':gap,'stationarity_max':stationarity,
                              'emissions_identity_residual_Mt':identity})
    with gzip.open(OUT/'certificates.jsonl.gz','at',encoding='utf-8') as stream:
        stream.write(json.dumps(record,separators=(',',':'))+'\n')
    return result,record

def totals(x):
    t={k:float(vector(k)@x) for k in ['FT','M','b','n','p','u','d','a','spill']}
    t.update(B=float(B@x),E=float(E@x),R_actual=float(R@x),rA=float(RA@x),rS=float(RS@x),H=float(H@x))
    t['rA_share']=t['rA']/(t['rA']+t['rS']) if abs(t['rA']+t['rS'])>1e-10 else None
    t['biomass_delta_from_reference']=t['B']-CAL['reference_biomass_EJyr']
    t['biomass_identity_residual']=t['biomass_delta_from_reference']-(t['FT']+t['M']-t['b'])
    t['electricity_identity_residual']=t['E']+.013993607719993506*t['FT']+.018144*t['M']-1.697648756472286*t['n']-t['spill']
    return t

def main():
    start=time.time()
    domain=[]
    for arm in ARMS:
        low,lc=solve(arm,'domain_min',R,domain=True)
        high,hc=solve(arm,'domain_max',-R,domain=True)
        row={'arm':arm,'min_status':int(low.status),'max_status':int(high.status),
             'R_min_Mt':float(low.fun) if low.success else None,'R_max_Mt':float(-high.fun) if high.success else None}
        domain.append(row)
    write_csv('feasible_domains.csv',domain)
    feasible=[]
    for arm in ARMS:
        sol,ce=solve(arm,'target_feasibility',np.zeros(N))
        feasible.append({'arm':arm,'target_R_Mt':CAL['target_R_Mtyr'],'status':int(sol.status),'message':sol.message})
    write_csv('target_feasibility.csv',feasible)
    if any(row['status']!=0 for row in feasible):
        (OUT/'run_status.json').write_text(json.dumps({'status':'STOP_TARGET_NOT_COMMON_FEASIBLE','calls':COUNTER},indent=2))
        print('STOP: fixed target not feasible in all arms',flush=True);return
    minE={};minB={}
    for arm in ARMS:
        sol,ce=solve(arm,'minimum_E',E);assert sol.success
        minE[arm]=float(sol.fun)
    commonE=max(minE.values())
    primary=[];regional=[];px={};optB={}
    for arm in ARMS:
        sol,ce=solve(arm,'primary_minimum_B',B,capE=commonE);assert sol.success
        px[arm]=sol.x.tolist();optB[arm]=float(sol.fun)
        primary.append({'arm':arm,'E_common_EJ':commonE,**totals(sol.x)})
        for r in AUDIT['regions']:
            regional.append({'arm':arm,'region':r,**{k:float(vector(k,r)@sol.x) for k in ['s','E','FT','M','b','n','p','u','d','a','spill']}})
    write_csv('primary_results.csv',primary);write_csv('selected_regional_flows.csv',regional)
    print('PRIMARY RESULTS: selected witnesses; alternate-optimum checks pending',flush=True)
    print(json.dumps(primary,indent=2),flush=True)
    for arm in ARMS:
        sol,ce=solve(arm,'minimum_B',B);assert sol.success
        minB[arm]=float(sol.fun)
    commonB=max(minB.values());reverse=[];rx={}
    for arm in ARMS:
        sol,ce=solve(arm,'reverse_minimum_E',E,capB=commonB);assert sol.success
        rx[arm]=sol.x.tolist()
        reverse.append({'arm':arm,'B_common_EJ':commonB,**totals(sol.x)})
    write_csv('reverse_priority_results.csv',reverse)
    state={'status':'MAIN_SOLVED_RANGES_PENDING','target_R_Mt':CAL['target_R_Mtyr'],
           'minE_by_arm':minE,'E_common_EJ':commonE,'B_primary_by_arm':optB,'primary_x':px,
           'minB_by_arm':minB,'B_common_EJ':commonB,'reverse_x':rx,'main_solve_calls':COUNTER,
           'input_sha256':hashlib.sha256((ROOT/'matched_lp_inputs.json').read_bytes()).hexdigest(),
           'protocol_sha256':hashlib.sha256((ROOT/'protocol.json').read_bytes()).hexdigest(),
           'run_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__,
           'solver':'scipy.optimize.linprog/highs-ds','solver_options':OPTIONS,'main_elapsed_seconds':time.time()-start,
           'scope':'one authored 1% target; source-counted reduced-model diagnostic; no empirical or legal-policy interpretation'}
    (OUT/'run_status.json').write_text(json.dumps(state,indent=2)+'\n')
    print('MAIN PHASE COMPLETED',COUNTER,'calls',flush=True)

def ranges():
    state=json.loads((OUT/'run_status.json').read_text())
    assert state['status']=='MAIN_SOLVED_RANGES_PENDING'
    assert state['input_sha256']==hashlib.sha256((ROOT/'matched_lp_inputs.json').read_bytes()).hexdigest()
    metrics={'electricity':E,'rA':RA,'rS':RS,'FT_feed':vector('FT'),'new_methanol_feed':vector('M'),
             'legacy_biomass_retirement':vector('b'),'ammonia':vector('n'),'shipping_petroleum_change':vector('p'),
             'marine_diesel':vector('d'),'electricity_spill':vector('spill')}
    spec=[('global','ALL',name,vec,'Mt/year' if name in ['rA','rS'] else 'EJ/year') for name,vec in metrics.items()]
    for r in AUDIT['regions']:
        for key,label in [('FT','FT_feed'),('M','new_methanol_feed'),('n','ammonia'),('p','shipping_petroleum_change'),('s','biomass_supply'),('E','electricity')]:
            spec.append(('regional',r,label,vector(key,r),'EJ/year'))
    rows=[]
    start=time.time()
    for tol in [1e-8,1e-9]:
        for arm in ARMS:
            for scope,region,name,vec,unit in spec:
                values=[]
                for direction,mult in [('min',1.),('max',-1.)]:
                    sol,ce=solve(arm,f'range_{name}_{direction}',mult*vec,capE=state['E_common_EJ'],
                                 bandB=(state['B_primary_by_arm'][arm],tol),
                                 metadata={'scope':scope,'region':region,'metric':name,'direction':direction,'unit':unit,'B_tolerance_EJ':tol})
                    assert sol.success,(arm,scope,region,name,tol,sol.message)
                    values.append(float(vec@sol.x))
                rows.append({'arm':arm,'scope':scope,'region':region,'metric':name,'unit':unit,'B_tolerance_EJ':tol,'minimum':values[0],'maximum':values[1]})
            write_csv('alternative_optimum_ranges.csv',rows)
            print('RANGES',tol,arm,'complete;',COUNTER,'range calls',flush=True)
    # Independent-pair difference envelopes. These do not fix allocations between arms.
    differences=[]
    for tol in [1e-8,1e-9]:
        look={(r['arm'],r['scope'],r['region'],r['metric']):r for r in rows if r['B_tolerance_EJ']==tol}
        for arm in ['A','S','AS']:
            for scope,region,name,vec,unit in spec:
                x=look[arm,scope,region,name];c=look['C',scope,region,name]
                differences.append({'arm_minus_C':arm,'scope':scope,'region':region,'metric':name,'unit':unit,
                                    'B_tolerance_EJ':tol,'minimum_difference':x['minimum']-c['maximum'],
                                    'maximum_difference':x['maximum']-c['minimum']})
    write_csv('independent_pair_difference_ranges.csv',differences)
    state.update(status='PILOT_SOLVED_AWAITING_INDEPENDENT_REVIEW',range_solve_calls=COUNTER,
                 total_solve_calls=state['main_solve_calls']+COUNTER,range_elapsed_seconds=time.time()-start)
    (OUT/'run_status.json').write_text(json.dumps(state,indent=2)+'\n')
    print('RANGE PHASE COMPLETED',COUNTER,'calls',flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['main','ranges'],required=True);args=ap.parse_args()
    if args.stage=='main':
        if (OUT/'certificates.jsonl.gz').exists():raise RuntimeError('Refusing to overwrite existing run; use a new dated output directory.')
        main()
    else:ranges()
