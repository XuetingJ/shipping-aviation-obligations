"""Scaled HiGHS dual simplex and post-solve verification in original units."""
import hashlib
import json
import numpy as np
from scipy.optimize import linprog
from inputs import check
from model import gamma, cn, j, d, m, ell, u, B0, em
from certify import certify

def fingerprint(z):
    h=hashlib.sha256()
    h.update(json.dumps(z['variables'],separators=(',',':')).encode())
    for key in sorted(set(z)-{'variables'}):
        x=np.array(z[key],dtype='<f8')
        x[x==0]=0.  # normalize signed zeros
        h.update(key.encode()+str(x.shape).encode()+x.tobytes())
    return h.hexdigest()

class Solver:
    def __init__(self):
        self.logs=[]
        self.solutions={}
        self.duals={}

    def run(self,model,name,tag,obj='B',direction=1,allow_empty=False,**options):
        z=model.case(name,**options)
        c=direction*(model.vec[obj] if isinstance(obj,str) else obj)
        Q,q,A,a=[z[k] for k in ('A_eq','b_eq','A_ub','b_ub')]
        qs=np.maximum(1,np.maximum(abs(Q).max(axis=1),abs(q)))
        ss=np.maximum(1,np.maximum(abs(A).max(axis=1),abs(a)))
        res=linprog(c,A_eq=Q/qs[:,None],b_eq=q/qs,A_ub=A/ss[:,None],b_ub=a/ss,
            bounds=z['bounds'],method='highs-ds',options={'primal_feasibility_tolerance':1e-10,
            'dual_feasibility_tolerance':1e-10,'presolve':True})
        record=dict(tag=tag,case=name,status=res.status,columns=len(c))
        self.logs.append(record)
        if res.status==2 and allow_empty:
            return None
        check(res.success,tag+' '+res.message)
        x=res.x
        y=res.eqlin.marginals/qs
        mult=res.ineqlin.marginals/ss
        lo,hi=res.lower.marginals,res.upper.marginals
        stats=certify(z,c,x,y,mult,lo,hi)
        record.update(stats)
        check(stats['pass'],f'{tag} certificate failed {stats}')
        out={k:float(t@x) for k,t in model.vec.items()}
        F,M,N,b,V=[out[k] for k in ['FT','M','n','b','V']]
        identities=[out['B']-B0-F-M+b, out['spill']-out['E']-model.ft_power*F+model.utility*N-em*M,
                    out['d']+V-d*F, out['a']-j*F]
        # Exclude uncredited diversion. The legacy road variant earns a distinct
        # road credit only through the refinery balance.
        rs=gamma*(d*F-V+m*M-ell*b)+cn*N
        net=gamma*(j-u)*F+rs+out.get('road_credit',0)
        check(max(map(abs,identities))<1e-8 and max(abs(out['rS']-rs),abs(out['R']-net))<1e-7,
              tag+' aggregate identity failed')
        # Enforce the energy tolerance on added cap and band rows too.
        count=len(options.get('extra_ub',()))
        if count:
            check(max(A[-count:]@x-a[-count:])<=1e-8,tag+' appended constraint')
        out.update(dual=stats['dual_objective'],objective=float(res.fun))
        record.update(out)
        if not tag.startswith('grid/'):
            check(tag not in self.solutions, 'Repeated solution key '+tag)
            self.solutions[tag]=x
            self.duals[tag]=np.r_[y,mult,lo,hi]
        return out
