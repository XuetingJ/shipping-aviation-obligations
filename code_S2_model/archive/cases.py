"""Original make_case function extracted from preflight.py, with study constants."""
import copy
from model import T as TARGET, W

def make_case(ds,name):
 d=ds['C']; k=name[0]; z=copy.deepcopy(d)
 # Remove exactly the archived final target equality; move its literal row/RHS to <=.
 z['A_eq']=z['A_eq'][:130];z['b_eq']=z['b_eq'][:130]
 z['A_ub'].append(copy.deepcopy(d['A_eq'][130]));z['b_ub'].append(d['b_eq'][130])
 if k=='G':
  z['A_ub']+=copy.deepcopy(ds['AS']['A_ub'][62:64]);z['b_ub']+=ds['AS']['b_ub'][62:64]
 elif k=='F':
  z['A_ub'] += [[-a for a in d['rA']],[-a for a in d['rS']]]
  z['b_ub'] += [-W*TARGET,-(1-W)*TARGET]
 for i,v in enumerate(z['variables']):
  if v[0]=='E' or (name[1]=='2' and v[0]=='b'): z['bounds'][i]=[0,0]
 z['policy_rows']=0 if k=='C' else 2
 z['scope']='W19-P0 minimum-net-target petroleum-displacement proxy diagnostic; no WTW claim'
 z['case_id']=name
 z['target_semantics']='R >= R_star; no net upper ceiling'
 z['obligation_design']={'C':'pooled','G':'exact gross split (both complementary floors)','F':'fixed absolute gross proxy floors'}[k]
 z['withdrawal']='original bounds' if name[1]=='1' else 'all b_r=0'
 z['R_star']=TARGET;z['w_A']=W
 return z
