"""Independent numerical primal/dual and exact rational Farkas certificate checks."""
import numpy as np
from fractions import Fraction

def certify(z,c,x,y,u,lm,um):
 c=np.asarray(c);x=np.asarray(x);y=np.asarray(y);u=np.asarray(u);lm=np.asarray(lm);um=np.asarray(um)
 Q=np.asarray(z['A_eq']);q=np.asarray(z['b_eq']);A=np.asarray(z['A_ub']);a=np.asarray(z['b_ub'])
 lo=np.array([-np.inf if b[0] is None else b[0] for b in z['bounds']]);hi=np.array([np.inf if b[1] is None else b[1] for b in z['bounds']]);lf=np.isfinite(lo);uf=np.isfinite(hi)
 assert all(np.isfinite(t).all() for t in [c,x,y,u,lm,um]),'nonfinite certificate'
 eq=Q@x-q;slack=a-A@x
 P=float(c@x);D=float(q@y+a@u+lo[lf]@lm[lf]+hi[uf]@um[uf])
 r={'energy_eq_EJ':float(max(abs(eq))), 'energy_ub_EJ':float(max(0,max(-slack[:60]))), 'proxy_ub_Mt':float(max(0,max(-slack[60:]))), 'bounds_EJ':float(max(0,max(lo-x),max(x-hi))), 'identity_Mt':float(abs(np.asarray(z['counted_reduction_vector'])@x-(np.asarray(z['rA'])+np.asarray(z['rS'])-np.asarray(z['auxiliary_emissions_penalty']))@x)), 'stationarity':float(max(abs(c-Q.T@y-A.T@u-lm-um))), 'dual_sign':float(max(0,max(u),max(-lm),max(um))), 'absent_bound_dual':float(max(0,max(abs(lm[~lf]),default=0),max(abs(um[~uf]),default=0))), 'complementarity':float(max(max(abs(u*slack)),max(abs(lm[lf]*(x[lf]-lo[lf])),default=0),max(abs(um[uf]*(hi[uf]-x[uf])),default=0))), 'objective_gap':abs(P-D),'primal_objective':P,'dual_objective':D}
 ok=max(r['energy_eq_EJ'],r['energy_ub_EJ'],r['bounds_EJ'])<=1e-8 and r['proxy_ub_Mt']<=1e-6 and r['identity_Mt']<=1e-7 and max(r['stationarity'],r['dual_sign'],r['absent_bound_dual'])<=1e-8*max(1,float(max(abs(c)))) and r['complementarity']<=1e-7*max(1,abs(P)) and r['objective_gap']<=1e-8*max(1,abs(P))
 return {'pass':bool(ok),**r}

def exact_farkas(z,certificate):
 """Rational proof for binary64 matrix values, not approximate ray status.
 A x<=a, Qx=q, -x<=-lo, x<=hi. lambda>=0, y free.
 Accept iff coefficients cancel exactly and combined RHS is negative.
 Multipliers must be rational strings (e.g. '1/3'); dimensions are checked.
 """
 f=lambda x:Fraction.from_float(float(x))
 Q=z['A_eq'];A=z['A_ub'];n=len(z['variables']);bounds=z['bounds']
 rows=list(A);rhs=list(z['b_ub'])
 for i,(lo,hi) in enumerate(bounds):
  for val,sign in [(lo,-1),(hi,1)]:
   if val is not None:
    row=[0]*n;row[i]=sign;rows.append(row);rhs.append(sign*val)
 lam=[Fraction(x) for x in certificate['lambda_inequalities_then_bounds']];y=[Fraction(x) for x in certificate['y_equalities']]
 assert len(lam)==len(rows) and len(y)==len(Q) and min(lam)>=0
 sums=[Fraction(0)]*n;r=Fraction(0)
 for mult,row,b in list(zip(lam,rows,rhs))+list(zip(y,Q,z['b_eq'])):
  if mult:
   r+=mult*f(b)
   for i,a in enumerate(row):
    if a:sums[i]+=mult*f(a)
 return {'pass':all(a==0 for a in sums) and r<0,'exact_RHS':str(r),'stationarity_exact_zero':all(a==0 for a in sums)}
