"""Rebuild Figure 4: two F2 endpoints and their exact-optimum interpolation."""
import numpy as np
from common import plt, values, save
v=values(4)
x=np.linspace(0,100,101)
spill=np.interp(x,[0,100],[v['spill all'],v['use all']])
ammonia=np.interp(x,[0,100],[v['ammonia spill'],v['ammonia use']])
net=np.interp(x,[0,100],[v['net lower'],v['net upper']])
T=v['net target']
fig,axs=plt.subplots(3,2,figsize=(7.09,7.1),gridspec_kw={'width_ratios':[1,1.55]},layout='constrained')
for i,(title,unit,yy,col,fmt) in enumerate([
    ('a  Unused electricity','EJ electricity/year',spill,'#9AA4A9','.4f'),
    ('c  Ammonia fuel','EJ fuel/year',ammonia,'#8562A1','.4f'),
    ('e  Net petroleum displacement','Mt proxy/year',net,'#239682','.3f')]):
    ax=axs[i,0]
    vals=yy[[0,-1]]
    ax.barh([0,1],vals,color=['#9AA4A9',col],height=.4)
    lim=max(vals)
    for j,z in enumerate(vals):ax.text(z+lim*.035,j,format(z,fmt),va='center',fontsize=8)
    ax.set(yticks=[0,1],yticklabels=['Spill all','Use all'],ylim=(1.5,-.5),xlim=(0,lim*1.34),xlabel=unit)
    ax.set_title(title,loc='left',fontsize=9,fontweight='bold')
for i,(title,unit) in enumerate([('b  Power split','EJ electricity/year'),('d  Fuel response','EJ fuel/year'),('f  Target and surplus','Mt proxy/year')]):
    ax=axs[i,1]
    if i==0:
        ax.plot(x,spill,c='#9AA4A9',label='Spilled')
        ax.plot(x,v['spill all']-spill,c='#8562A1',label='To ammonia')
        ax.legend(frameon=False,ncol=2,fontsize=8)
    elif i==1:
        ax.plot(x,ammonia,c='#8562A1');ax.scatter(x[[0,-1]],ammonia[[0,-1]],c='#8562A1',s=16)
    else:
        ax.fill_between(x,T,v['net lower'],color='#DDCAA7',alpha=.6,label='Compulsory surplus')
        ax.fill_between(x,v['net lower'],net,color='#B5DAD0',label='Additional ammonia credit')
        ax.axhline(T,ls=':',c='#333333',lw=.85)
        ax.text(2,T+.25,'Target',fontsize=7,va='bottom')
        ax.plot(x,net,c='#239682')
        ax.legend(frameon=False,fontsize=7,loc='center right')
    ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    ax.set(xlim=(0,100),xticks=[0,50,100],xlabel='FT net process electricity used for ammonia (%)',ylabel=unit)
    ax.set_title(title,loc='left',fontsize=9,fontweight='bold')
save(fig,4)
