"""Compare solver outputs with printed tables and source data for figures."""
import csv
import decimal
import numpy as np
from inputs import BASE, REGIONS, check
from model import (B0, W, T, j, d, u, e, m, em, ell, gamma, eta, debit, cn, f,
                   meth, two, af, am, share, threshold, F0, FG, R0, R1)

def getrows(path):
    with path.open(encoding='utf-8-sig',newline='') as fh:
        return list(csv.reader(fh))

def display(s):
    s=s.strip().replace(' ','').replace('−','-').replace('×10⁻⁹','e-9').replace('×10^','e')
    if s=='80/0.9':
        return 80/.9,1e-12
    scale=.01 if s.endswith('%') else 1.
    num=decimal.Decimal(s.rstrip('%'))
    tol=1e-8 if num==0 else 0.5*10**num.as_tuple().exponent
    return float(num)*scale, tol*scale+1e-14

def constructions():
    j2,d2,n2,p2,u2,acid=[two[k] for k in ['jet','diesel','naphtha','net_electricity',
                                         'aux_diesel_EJ_EJ','acetic_acid_kg_GJ']]
    rows=[]
    for mode in ('methanol','FT'):
        jet,diesel,aux,other=(0,0,0,m) if mode=='methanol' else (j,d,u,0)
        mat=[[j2+d2-u2,jet+diesel-aux+other],[j2-W*(j2+d2),jet-W*(jet+diesel+other)]]
        z,x=np.linalg.solve(mat,[T/gamma,0])
        F,M=(0,x) if mode=='methanol' else (x,0)
        a,b=z*j2+j*F,z*d2+d*F
        rows.append([z,F,M,z+x,a,b,n2*z,acid*z,a/(a+b+m*M)])
    return [j2,d2,n2,p2,u2,acid],list(zip(*rows))

def analytical():
    # Aggregate bounds and equality conditions (S3-S5). These expressions
    # alone do not certify regional feasibility.
    def witness(F,M,b,N):
        A=gamma*j*F
        S=gamma*(d*F+m*M-ell*b)+cn*N
        H=gamma*u*F
        return dict(FT=F,M=M,b=b,n=N,rA=A,rS=S,H=H,R=A+S-H,B=B0+F+M-b,
                    spill=e*F+em*M-eta*N,E=0.,d=d*F,a=j*F,p=ell*b-m*M-.9*N-d*F)
    pool=witness(0,T/am,0,T/am*em/eta)
    def binding(F):
        return witness(F,0,(af*F-T)/(gamma*ell),e*F/eta)
    ends=[witness(F0,0,0,N) for N in (0,e*F0/eta)]
    main=dict(C1=pool,G1=binding(FG),F1=binding(F0),C2=pool,G2=None,F2=ends[1])
    matched=[witness(0,R/am,0,em*R/(am*eta)) for R in (R0,R1)]
    return dict(main=main,ends=ends,matched=matched)

def headline(z):
    naph=f['naphtha']
    ans=dict(reference_biomass=B0,minimum_target=T,share_bound=share,required_share=W,
             credit_FT=af,credit_methanol=am,threshold=threshold,
             diversion_fraction=threshold/(d*FG),naphtha_share_bound=j/(j+d+naph),
             alternative_methanol_credit=(120.6*gamma+3.8*cn/eta)/207.5)
    for end,plan,match in zip(['lower','upper'],z['ends'],z['matched']):
        R=plan['R']
        ans[end]=dict(R=R,excess_percent=100*(R/T-1),C2_extra=match['B']-B0,F2_extra=plan['B']-B0,
                      premium=plan['B']-match['B'],ratio=(plan['B']-B0)/(match['B']-B0),
                      premium_percent_total=100*(plan['B']/match['B']-1),
                      ratio_if_naphtha_credited=F0*am/(R+gamma*naph*F0))
    return ans

def compare(z,data=None):
    log=[]
    def add(src,label,expected,value,tol=None):
        if value is None:
            ok=expected in ['—','Infeasible','Not defined']
            err=None
        else:
            ref,rounding=display(expected)
            tol=rounding if tol is None else tol
            err=abs(ref-value)
            ok=err<=tol
        log.append(dict(source=src,item=label,reported=expected,computed=value,absolute_error=err,
                        tolerance=tol,passed=bool(ok)))
    def table(tag,rows,start=1):
        file=BASE/'reference'/('Table_'+tag+'.csv')
        header,*original=getrows(file)
        for row,result in zip(original,rows,strict=True):
            for col,s,x in zip(header[start:],row[start:],result,strict=True):
                add('Table '+tag,row[0]+' | '+col,s,x)
    main=z['main']
    # For reproducible selection use the upper F2 optimum in Table 1 and S6-S7.
    selected={**main,'F2':z['ends'][1]}
    def choose(k,fields):
        return [selected[k][key] if selected[k] else None for key in fields.split()]
    order=['C1','G1','F1','C2','G2','F2']
    for tab in ['1','S6']:
        table(tab,[choose(k,'B rA rS H R') for k in order])
    table('S7',[choose(k,'FT M n b E spill') for k in order])
    table('S4',[[x] for x in (j,d,u,e,m,em,ell,eta,gamma,debit,cn,f['naphtha'],meth['district_heat_export'])],2)
    table('S5',[[r[k] for k in ['R','B','n','spill']] for r in z['ends']])
    table('S20',[[x['R'],y['B'],x['B'],x['B']-y['B']] for x,y in zip(z['ends'],z['matched'])])
    coeff,rows=constructions()
    for entry,x in zip(getrows(BASE/'reference/Table_S14.csv')[1:],coeff,strict=True):
        add('Table S14',entry[0],entry[1],x)
    table('S15',rows)
    if data:
        regional=[]
        for r in REGIONS:
            a=data['region'][r]
            regional.append([a['B0'],sum(a['s']),sum(a['a']),sum(a['petro']),a['b']])
        table('S3',regional+[np.sum(regional,axis=0)])
        contrasts=[]
        for line in getrows(BASE/'reference/Table_S8.csv')[1:]:
            a,b=[main[k] for k in line[0].split('-')]
            eps=1e-8*(max(1,abs(a['B']))+max(1,abs(b['B'])))
            contrasts.append([a['B']-b['B'],a['dual']-b['B']-eps,a['B']-b['dual']+eps])
        table('S8',contrasts)
        def exact_rows(k):
            a=z['primary'][k]
            b=z['reverse'][k]
            return ([a['B'],a['B']-B0,a['E'],a['R'],a['rA'],a['rS'],a['H']],
                    [a['FT'],a['M'],a['b'],a['a'],a['d'],m*a['M'],ell*a['b'],e*a['FT']+em*a['M'],
                     a['n'],.9*a['n'],a['p']],
                    [b[x] for x in ('B','E','FT','M','b','n','d','a','u','p')])
        for k,h in [('C','S'),('A','AS')]:
            for x,y in zip(exact_rows(k),exact_rows(h)):
                check(max(abs(np.array(x)-y))<1e-8,'Grouped columns differ')
        for tab,left,right in zip(('S9','S10','S11'),exact_rows('C'),exact_rows('AS')):
            table(tab,zip(left,right))
        for r,k,lo,hi in getrows(BASE/'reference/Table_S12.csv')[1:]:
            for i,(side,s) in enumerate([('min',lo),('max',hi)]):
                add('Table S12',f'{r} {k} {side}',s,z['regional'][r,k][i])
        table('S13',z['utility'])
        out=[]
        for label in ('closed','threshold','open'):
            g,h=z['outlet'][label]
            out.append([g['B'] if g else None,h['B'],g['B']-h['B'] if g else None])
        table('S19',out)
        add('Table S19','threshold','0.080006735',z['detail']['cap'])
        add('SI S13','selected R','37.4479',z['detail']['selected_R'])
        add('SI S13','minimum V at T','0.0784',z['detail']['target_V'])
        add('SI S13','diversion %','40.1903',z['detail']['percent'])
        for k,s in zip(('FT','NH3','B','ΔP'),('6.7259e-7','5.5441e-9','3.2235e-7','1.2226e-7')):
            add('SI S7','band shift '+k,s,z['changes'][k])
    h=headline(z)
    for k,s in [('lower','1.92'),('upper','1.87')]:
        add('Summary','ratio '+k,s,h[k]['ratio'])
    for k,s in [('share_bound','0.5962'),('required_share','0.7117'),('naphtha_share_bound','0.383'),
                ('credit_FT','27.7397'),('credit_methanol','51.9972'),('alternative_methanol_credit','52.4822')]:
        add('Text',k,s,h[k])
    low,high=z['ends']
    fig2=[share,W,main['C2']['rS'],main['C2']['rA'],low['rS'],low['rA'],high['rS'],high['rA'],(1-W)*T,W*T]
    fig4=[low['spill'],high['spill'],low['n'],high['n'],low['R'],high['R'],T]
    for num in (2,3,4,5) if data else (2,3,4):
        rows=getrows(BASE/'figures'/f'figure{num}_values.csv')[1:]
        for i,(label,s,source) in enumerate(rows):
            if num==2:
                value=fig2[i]
            elif num==3:
                key,item=label.split(' ',1)
                a=selected[key]
                value={'a FT feed':a['FT'],'a methanol feed':a['M'],'a withdrawal (subtracted)':a['b'],
                       'b jet':a['a'],'b diesel':a['d'],'b methanol':m*a['M'],'b ammonia':a['n'],
                       'c aviation':a['rA'],'c shipping':a['rS'],'c auxiliary debit (subtracted)':a['H'],
                       'increment':a['B']-B0,'net credit':a['R'],'target line':T,'d FT':a['FT'],
                       'd methanol':a['M'],'d withdrawal':a['b'],'d net increase':a['B']-B0}[item]
            elif num==4:
                value=fig4[i]
            else:
                r,metric,side=label.split()
                value=z['regional'][r,metric][int(side=='maximum')]
            add(f'Figure {num}',label,s,value,1e-8 if num==5 else 2e-6)
    return log
