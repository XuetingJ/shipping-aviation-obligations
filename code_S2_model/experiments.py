"""Benchmark, exact-target and supporting experiments, including SI S13."""
import json
from itertools import product
from model import (Model, BASE, T, B0, W, QJET, j, d, u, e, ell, gamma, eta, cn, R0, R1,
                   share, threshold, REGIONS, check)
from solver import fingerprint

def near(x,y,label,tol=1e-8):
    check(abs(x-y)<=tol,f'{label}: {x} vs {y}')

def exact(data,run,delta=0.,prefix='exact'):
    model=Model(data,utility=eta+delta)
    a=model.vec
    arms=['C','A','S','AS']
    def step(k,stage,objective,limits=()):
        return run(model,k,f'{prefix}/{k}/{stage}',objective,extra_ub=limits)
    capE=max(step(k,'E','E')['objective'] for k in arms)
    near(capE,0,'Zero common electricity')
    primary={k:step(k,'primary','B',[(a['E'],capE)]) for k in arms}
    floor=max(step(k,'B','B')['objective'] for k in arms)
    reverse={k:step(k,'reverse','E',[(a['B'],floor)]) for k in arms}
    L=sum(max(0.,row['B0']-min(row['b'],sum(row['u'])/ell)) for row in data['region'].values())
    near(floor,L,'S29')
    for k in arms:
        near(reverse[k]['B'],L,k+' floor')
    return primary,reverse

def ranges(model,run,primary):
    a=model.vec
    best=primary['AS']['objective']
    endpoints={}
    metrics={'FT':'FT','NH3':'n','B':'s','ΔP':'p'}
    for eps in (1e-9,1e-8):
        limits=[(a['E'],0),(a['B'],best+eps),(-a['B'],-best+eps)]
        for r,(label,k),sign in product(REGIONS,metrics.items(),(1,-1)):
            tag=f'AS/{eps}/{r}/{label}/{sign}'
            res=run(model,'AS',tag,model.ind(k,r),direction=sign,extra_ub=limits)
            endpoints[eps,r,label,sign]=sign*res['objective']
    changes={k:max(abs(endpoints[1e-9,r,k,s]-endpoints[1e-8,r,k,s])
                  for r,s in product(REGIONS,[1,-1])) for k in metrics}
    return {(r,k):[endpoints[1e-9,r,k,s] for s in (1,-1)]
            for r,k in product(REGIONS,metrics)},changes

def outlet_study(data,run,main,ends):
    model=Model(data,outlet='diversion')
    a=model.vec
    g=run(model,'G2','outlet/threshold','V')
    cap=g['V']
    near(cap,threshold,'Diversion threshold',1e-10)
    near(g['R'],T,'Threshold target')
    near(g['n'],0,'Threshold ammonia')
    cases={}
    for label,bound in [('closed',0),('below',cap-1e-7),('rounded',.0800),
                        ('threshold',cap),('open',None)]:
        limits=[] if bound is None else [(a['V'],bound)]
        sol=run(model,'G2','outlet/G2/'+label,extra_ub=limits,allow_empty=True)
        if label in ('closed','below','rounded'):
            check(sol is None,'Unexpected feasibility: '+label)
        else:
            check(sol is not None,'Expected feasible outlet')
            near(sol['R'],T,label+' G2 displacement')
        if label in ('below','rounded'):
            continue
        floor=run(model,'F2','outlet/F2/'+label,extra_ub=limits)
        near(floor['B'],main['F2']['B'],label+' F2 biomass')
        cases[label]=(sol,floor)
        if label!='closed':
            fixed=[(a['B'],floor['B'])]
            for s,expected in [(1,T),(-1,ends[1]['R'])]:
                ep=run(model,'F2',f'outlet/{label}/endpoint/{s}','R',direction=s,
                       extra_eq=fixed,extra_ub=limits)
                near(ep['R'],expected,label+' F2 displacement')
    # Exhibit the reported alternative optimum by using the full cap and
    # maximizing ammonia, without imposing the published displacement.
    fixed=[(a['B'],main['F2']['B'])]
    selected=run(model,'F2','outlet/full_cap','n',direction=-1,
                 extra_eq=fixed+[(a['V'],cap)])
    near(selected['R'],R1-gamma*cap,'Full cap witness')
    exactV=run(model,'F2','outlet/exact','V',extra_eq=fixed+[(a['R'],T)],extra_ub=[(a['V'],cap)])
    near(exactV['V'],(R0-T)/gamma,'Minimum diversion at target')
    return cases,dict(cap=cap,percent=100*cap/(d*g['FT']),target_V=exactV['V'],
                      selected_R=selected['R'],selected_N=selected['n'],spill_G=g['spill'])

def old_comparison(data,run):
    # Distinct jet delivery and methanol retention comparison in S7.
    f=QJET/j
    low=gamma*(j+d-u)*f
    high=low+cn*e*f/eta
    targets=[low/2,high/2,gamma*QJET,low,(low+high)/2,high,2*low,2*high]
    good=bad=pairs=0
    results={}
    for label,out in [('marine',None),('road','road')]:
        model=Model(data,outlet=out)
        a=model.vec
        maxu=sum(sum(x['u']) for x in data['region'].values())
        def solve(lp,tag,goal,limits):
            first=run(lp,'legacy',tag+'/E','E',target=goal,extra_ub=limits,allow_empty=True)
            if first is None:
                return None
            return run(lp,'legacy',tag+'/B',target=goal,extra_ub=limits,
                       extra_eq=[(lp.vec['E'],first['E'])])
        for scale,i,ret in product([.5,1.,2.],range(8),[0,.99,1.]):
            limits=[(-a['a'],-scale*QJET)]
            if ret:
                limits.append((a['u'],(1-ret)*maxu))
            tag=f'grid/{label}/{scale}/{i}/{ret}'
            row=solve(model,tag,targets[i],limits)
            results[label,scale,i,ret]=row
            if row is None:
                bad+=1
                continue
            good+=1
            if ret==.99:
                ref=results[label,scale,i,0]
                for k in ('E','B'):
                    near(row[k],ref[k],'99% retention')
                pairs+=1
        off=Model(data,outlet=out,ft_power=0.)
        for i in (3,4,5):
            ad,asd=[results[label,1.,i,s] for s in (0,1.)]
            near(asd['B']-ad['B'],(high-targets[i])/(gamma*ell),'S33')
            service=solve(model,f'service/{label}/{i}',targets[i],
                          [(-a['a'],-QJET),(a['u']-.9*a['n']-a['d'],0)])
            for k in ('E','B'):
                near(service[k],ad[k],f'Service {k}')
            for retain in (0,1):
                limits=[(-a['a'],-QJET)]+([(a['u'],0)] if retain else [])
                no_power=solve(off,f'off/{label}/{i}/{retain}',targets[i],limits)
                if retain==0:
                    ad_off=no_power['B']
                else:
                    near(no_power['B'],ad_off,'AD and ASD with no FT power')
                    if i==3:
                        near(ad_off,asd['B'],'Lower target with no FT power')
    check((good,bad,pairs)==(108,36,30),'Legacy sensitivity counts')
    return dict(R0=low,R1=high,gap_PJ=1000*(high-low)/(gamma*ell),feasible=good,infeasible=bad,
                retention_pairs=pairs)

def study(data,solver):
    model=Model(data)
    a=model.vec
    run=solver.run
    digests=json.loads((BASE/'matrix_digests.json').read_text())
    for name,sha in digests.items():
        check(fingerprint(model.case(name))==sha,name+' matrix differs from archive')
    from replay import validate
    validate(model)
    main={k:run(model,k,'main/'+k,allow_empty=(k=='G2'))
          for k in ['C1','G1','F1','C2','G2','F2']}
    check(main['G2'] is None and share<W,'G2 bound and solver disagree')
    ends=[]
    for s,goal in [(1,R0),(-1,R1)]:
        row=run(model,'F2',f'F2/{s}','R',direction=s,extra_eq=[(a['B'],main['F2']['B'])])
        near(row['R'],goal,'F2 endpoint')
        ends.append(row)
    matched=[run(model,'C2','matched/'+str(i),target=row['R']) for i,row in enumerate(ends)]
    for row,base in zip(ends,matched):
        near(row['R'],base['R'],'Matched net displacement')
    cases,detail=outlet_study(data,run,main,ends)
    primary,reverse=exact(data,run)
    regional,changes=ranges(model,run,primary)
    utilities=[]
    for rate in (0,200,250,400):
        delta=(5.3/82.3+.839*rate*.0036/18.9)/.99 if rate else 0.
        p,r=exact(data,run,delta,'utility/'+str(rate)) if rate else (primary,reverse)
        utilities.append([delta,eta+delta,p['AS']['B']-p['C']['B'],r['AS']['E']-r['C']['E']])
    # Test the value function and the pooled chord at selected caps (S30-S31).
    ec,ea=reverse['C']['E'],reverse['AS']['E']
    L=reverse['C']['B']
    for i,cap in enumerate((ec/2,ec,(ec+ea)/2,ea,ea*1.1)):
        for k in ['A','AS','C']:
            row=run(model,k,f'cap/{i}/{k}',extra_ub=[(a['E'],cap)])
            if k!='C':
                near(row['B'],max(L,primary['AS']['B']-cn/eta/(gamma*ell)*cap),'S30')
            else:
                check(row['B']<=max(L,primary['C']['B']+(L-primary['C']['B'])*cap/ec)+1e-8,'S31')
    legacy=old_comparison(data,run)
    return dict(main=main,ends=ends,matched=matched,outlet=cases,detail=detail,primary=primary,
                reverse=reverse,regional=regional,changes=changes,utility=utilities,legacy=legacy)
