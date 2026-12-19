"""Annual ten-region LP. Row and column order follow the original frozen design."""
import json
import numpy as np
from inputs import BASE, REGIONS, AIR, SHIP, GRADES, check

TECH=json.loads((BASE/'coefficients.json').read_text())
f,meth,two=TECH['FT'],TECH['Green'],TECH['2B']
j,d,u,e = (f[k] for k in ['jet','diesel','aux_fossil_diesel','net_E'])
m,em = meth['methanol'],meth['net_electricity_export']
ell,eta,gamma,debit = 0.6,1/(0.7*0.85*0.99),80/0.9,4.023
cn=80-debit
# Aggregate constants are independent of the rounded regional entries in S3.
T=36.589123884937685
W=0.7117250177273261
B0=36.82243719683125
QJET=TECH['jet_floor_S7']
F0=W*T/(gamma*j)
FG=W*T/(gamma*(j-W*u))
share=j/(j+d)
threshold=FG*(d-j*(1-W)/W)
af=gamma*(j+d-u)+cn*e/eta
am=gamma*m+cn*em/eta
R0=gamma*(j+d-u)*F0
R1=af*F0

class Model:
    def __init__(self, data, utility=eta, outlet=None, ft_power=e):
        self.utility=utility
        self.outlet=outlet
        self.ft_power=ft_power
        rows=data['region']
        pa,ps=data['aviation'],data['shipping']
        w,ws=pa/(pa+ps),ps/(pa+ps)
        check(w==W and .01*gamma*(pa+ps)==T,'Share or target drift')
        check(abs(sum(x['B0'] for x in rows.values())-B0)<1e-12,'Baseline drift')
        v,bounds=[],[]
        def add(k,r,sub='',lo=0,hi=None):
            v.append([k,r,sub])
            bounds.append([lo,hi])
        for r in REGIONS:
            a=rows[r]
            add('b',r,hi=a['b'])
            add('E',r)
            add('q',r,hi=a['q'])
            for i,z in enumerate(a['rho']):
                add('rho',r,'oil'+str(i+1),hi=z)
            for i,k in enumerate(AIR):
                add('a',r,k,hi=a['a'][i])
            for i,k in enumerate(SHIP):
                add('u',r,k,lo=None,hi=a['u'][i])
                add('n',r,k)
                add('p',r,k,lo=-a['petro'][i])
        for r in REGIONS:
            for k in ['FT','M','spill']:
                add(k,r)
        for r in REGIONS:
            for i,g in enumerate(GRADES):
                add('s',r,g,hi=rows[r]['s'][i])
        for r in REGIONS:
            for k in SHIP:
                add('d',r,k)
        if outlet:
            check(outlet in ('diversion','road'),'Unknown outlet')
            for r in REGIONS:
                add('V',r,hi=rows[r]['road'] if outlet=='road' else None)
        self.v=v
        self.bounds=bounds
        self.vec={k:self.ind(k) for k in ('a','p','q','b','u','n','FT','M','s','E','d','spill','V')}
        self.vec.update(B=self.vec['s'],R=80*self.vec['q']-debit*self.vec['n'],
                        rA=gamma*self.vec['a'],rS=-gamma*self.vec['p']-debit*self.vec['n'],
                        H=gamma*u*self.vec['FT'])
        # The old S7 road experiment displaces road petroleum. S13 diversion never does.
        if outlet=='road':
            self.vec['road_credit']=gamma*self.vec['V']
        self.hA=w*(self.vec['rA']+self.vec['rS'])-self.vec['rA']
        self.hS=ws*(self.vec['rA']+self.vec['rS'])-self.vec['rS']
        Q=np.zeros((130,len(v)))
        rhs=np.zeros(130)
        A=np.zeros((60,len(v)))
        lim=np.zeros(60)
        for i,r in enumerate(REGIONS):
            def x(k,sub=None):
                return self.ind(k,r,sub)
            k=i*11
            Q[k]=x('a')-j*x('FT')
            Q[k+1]=ell*x('b')-x('u')-m*x('M')
            Q[k+2]=.9*x('q')-x('a')+x('p')+u*x('FT')
            if outlet=='road':
                Q[k+2]-=x('V')
            Q[k+3]=x('q')-x('rho')
            Q[k+4]=x('E')-utility*x('n')+ft_power*x('FT')+em*x('M')-x('spill')
            for h,mode in enumerate(SHIP):
                Q[k+5+h]=-x('u',mode)+.9*x('n',mode)+x('p',mode)+x('d',mode)
                A[i*6+h]=x('u',mode)+.05*x('n',mode)-x('p',mode)-x('d',mode)
                lim[i*6+h]=rows[r]['pilot'][h]
            Q[110+i*2]=x('d')+x('V')-d*x('FT')
            Q[111+i*2]=x('b')-x('FT')-x('M')+x('s')
            rhs[111+i*2]=rows[r]['B0']
        self.base=(Q,rhs,A,lim)

    def ind(self,k,r=None,sub=None):
        return np.array([float(a==k and (r is None or b==r) and (sub is None or c==sub))
                         for a,b,c in self.v])

    def case(self, name, target=T, extra_eq=(), extra_ub=()):
        Q,rhs,A,lim=self.base
        bounds=self.bounds.copy()
        a=self.vec
        eq,ub=[],[]
        if name!='legacy':
            ub.extend([(-a['rA'],0),(-a['rS'],0)])
        if name in ('C1','G1','F1','C2','G2','F2'):
            ub.append((-a['R'],-target))
            if name[0]=='G':
                ub.extend([(self.hA,0),(self.hS,0)])
            if name[0]=='F':
                ub.extend([(-a['rA'],-W*T),(-a['rS'],-(1-W)*T)])
            for i,(k,r,sub) in enumerate(self.v):
                if k=='E' or (k=='b' and name[1]=='2'):
                    bounds[i]=[0,0]
        else:
            check(name in ['C','A','S','AS','legacy'],name)
            eq.append((-a['R'],-target))
            if name in ('A','AS'):
                ub.append((self.hA,0))
            if name in ('S','AS'):
                ub.append((self.hS,0))
        eq.extend(extra_eq)
        ub.extend(extra_ub)
        def append(mat,vec,rows):
            if not rows:
                return mat,vec
            return np.vstack([mat]+[x for x,y in rows]), np.r_[vec,[y for x,y in rows]]
        Q,rhs=append(Q,rhs,eq)
        A,lim=append(A,lim,ub)
        # S7 road credit is included only in the total accounting check.
        return dict(variables=self.v,bounds=bounds,A_eq=Q,b_eq=rhs,A_ub=A,b_ub=lim,
                    rA=a['rA'],rS=a['rS']+a.get('road_credit',0),objective_E=a['E'],
                    objective_B=a['B'],auxiliary_emissions_penalty=a['H'],counted_reduction_vector=a['R'])
