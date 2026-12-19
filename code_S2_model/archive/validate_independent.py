"""Separate cellwise specification validator; never imports the matrix builder."""
import copy, struct

def bits(x):
 if x is None:return None
 return struct.pack('!d',float(x))
def same(a,b):
 if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
 if isinstance(a,(float,int)) and isinstance(b,(float,int)):return bits(a)==bits(b)
 return a==b

def validate_case(ds,z,name):
 def require(ok,why):
  if not ok:raise ValueError(name+': '+why)
 d=ds['C'];require(z['case_id']==name,'case identity');require(len(z['variables'])==400,'columns')
 for key in ['variables','objective_B','objective_E','rA','rS','auxiliary_emissions_penalty','counted_reduction_vector']:
  require(same(z[key],d[key]),key)
 require(same(z['A_eq'],d['A_eq'][:130]),'physical equality coefficients')
 require(same(z['b_eq'],d['b_eq'][:130]),'physical equality RHS')
 require(same(z['A_ub'][:62],d['A_ub']),'physical and non-deterioration inequalities')
 require(same(z['b_ub'][:62],d['b_ub']),'physical inequality RHS')
 require(len(z['A_ub'])==(63 if name[0]=='C' else 65),'inequality count')
 require(len(z['b_ub'])==len(z['A_ub']),'RHS count')
 require(same(z['A_ub'][62],d['A_eq'][130]) and same(z['b_ub'][62],d['b_eq'][130]),'minimum net target')
 require(z['target_semantics']=='R >= R_star; no net upper ceiling','target metadata')
 require(z['R_star']==36.589123884937685 and z['w_A']==0.7117250177273261,'constants')
 if name[0]=='G':
  require(same(z['A_ub'][63:],ds['AS']['A_ub'][62:]),'literal original complementary gross rules')
  require(same(z['b_ub'][63:],ds['AS']['b_ub'][62:]),'gross RHS')
 if name[0]=='F':
  require(same(z['A_ub'][63],[-a for a in d['rA']]),'absolute aviation credit')
  require(same(z['A_ub'][64],[-a for a in d['rS']]),'absolute shipping credit')
  require(same(z['b_ub'][63:],[-.7117250177273261*36.589123884937685,-(1-.7117250177273261)*36.589123884937685]),'fixed floors')
 require(len(z['bounds'])==400,'bounds count')
 for i,var in enumerate(d['variables']):
  expected=[0,0] if var[0]=='E' or (var[0]=='b' and name[1]=='2') else d['bounds'][i]
  require(same(z['bounds'][i],expected),'bound '+str(i))
 return True

def mutation_tests(ds,cases):
 changes={
 'physical_coefficient':lambda z:z['A_eq'][0].__setitem__(0,z['A_eq'][0][0]+.001),
 'service_rhs':lambda z:z['b_eq'].__setitem__(5,.001),
 'biomass_objective':lambda z:z['objective_B'].__setitem__(0,1),
 'missing_shipping_floor':lambda z:(z['A_ub'].pop(),z['b_ub'].pop()),
 'net_target_doubled':lambda z:z['b_ub'].__setitem__(62,2*z['b_ub'][62]),
 'external_electricity_reenabled':lambda z:z['bounds'].__setitem__(1,[0,None]),
 'withdrawal_reenabled':lambda z:z['bounds'].__setitem__(0,ds['C']['bounds'][0]),
 'absolute_floor_uses_gross_rule':lambda z:z['A_ub'].__setitem__(63,ds['AS']['A_ub'][62]),
 'column_label_changed':lambda z:z['variables'][0].__setitem__(1,'WRONG'),
 'target_metadata_changed':lambda z:z.__setitem__('target_semantics','R = R_star'),
 }
 results={}
 for label,mutate in changes.items():
  z=copy.deepcopy(cases['F2']);mutate(z)
  try:validate_case(ds,z,'F2');results[label]=False
  except ValueError:results[label]=True
 return results
