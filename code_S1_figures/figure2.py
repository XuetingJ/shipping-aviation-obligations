"""Rebuild Figure 2: gross-credit geometry with reference methanol feed held fixed."""
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from common import plt, values, save
v=values(2)
T=v['C2 shipping']
x=np.linspace(0,45,300)
ft,g=v['FT jet-share ceiling'],v['prescribed aviation share']
fy,gy=[x*a/(1-a) for a in (ft,g)]
fig,ax=plt.subplots(figsize=(7.09,5.25),layout='constrained')
ax.fill_between(x,fy,55,where=fy<=55,interpolate=True,color='#E8B59E',alpha=.76)
ax.fill_between(x,0,np.maximum(T-x,0),color='#DCE4EA',alpha=.72)
ax.plot(x,fy,color='#567D93',lw=2)
ax.plot(x,gy,color='#B18161',lw=2)
xf,yf=v['shipping floor'],v['aviation floor']
ax.axvline(xf,ls='--',color='#4D8A7C',lw=1)
ax.axhline(yf,ls='--',color='#4D8A7C',lw=1)
ax.text(xf+1,7,'F: shipping\nminimum')
ax.text(34,27.2,'F: aviation minimum')
ax.text(3,45,'G infeasible:\nabove FT jet-share ceiling')
xx=[v['F2 lower shipping'],v['F2 upper shipping']]
yy=[v['F2 lower aviation'],v['F2 upper aviation']]
ax.plot(xx,yy,'s-',color='#3F806B',zorder=4)
ax.annotate('F2 attained optimal interval',(xx[-1],yy[-1]),(24,32),arrowprops={'arrowstyle':'->'})
ax.scatter(T,v['C2 aviation'],c='black',s=28,zorder=4,clip_on=False)
ax.annotate('C2 optimum (pooled)',(T,v['C2 aviation']),(24,7),arrowprops={'arrowstyle':'->'})
ax.set(xlim=(0,45),ylim=(0,55),
    xlabel='Shipping gross contribution (Mt petroleum proxy/year)',
    ylabel='Aviation gross contribution (Mt petroleum proxy/year)')
ax.legend(handles=[Patch(color='#EDC5B1',label='Excluded by joint-product ratio'),
    Patch(color='#E4EAEF',label='Gross total below net target'),
    Line2D([],[],color='#567D93',label=f'FT jet-share ceiling, j/(j + d) = {100*ft:.1f}%'),
    Line2D([],[],color='#B18161',label=f'G: prescribed share, w = {100*g:.2f}%')],
    loc='upper right',fontsize=8,
    frameon=True,facecolor='white',framealpha=0.88,edgecolor='none')
save(fig,2)