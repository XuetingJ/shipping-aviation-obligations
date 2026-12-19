"""Rebuild Figure 3: selected optima across the six benchmark cases."""
from common import plt, values, save
v=values(3)
fig=plt.figure(figsize=(7.09,8.7))
grid=fig.add_gridspec(4,6,height_ratios=[1,1,1,1.35],
                      left=.105,right=.982,bottom=.075,top=.935,wspace=.78,hspace=.70)
defs=[
 ('a  Biomass account','EJ feed/year',[('a FT feed','New FT','#DE9B64'),('a methanol feed','New methanol','#719DAA'),('a withdrawal (subtracted)','Ref. feed reduced','#9477A7')],'increment',(-.23,1.78)),
 ('b  New fuel outputs','EJ fuel/year',[('b jet','FT jet','#346D91'),('b diesel','FT diesel','#72A0BD'),('b methanol','New methanol','#719DAA'),('b ammonia','Ammonia','#75B5A4')],None,(0,.57)),
 ('c  Sector contributions','Mt petroleum proxy/year',[('c aviation','Aviation','#618CAA'),('c shipping','Shipping','#D6A069'),('c auxiliary debit (subtracted)','Auxiliary debit','#9477A7')],'net credit',(-2.5,50))]
for j,(title,unit,series,net,ylim) in enumerate(defs):
    for i,family in enumerate('CGF'):
        ax=fig.add_subplot(grid[i,2*j:2*j+2])
        for k in [1,2]:
            c=family+str(k)
            if c=='G2':
                ax.text(k,ylim[1]*.38,'×\nInfeasible',ha='center',fontsize=7)
                continue
            pos=0
            for suffix,label,col in series:
                y=v[c+' '+suffix]
                if suffix.endswith('(subtracted)'): ax.bar(k,-y,.48,color=col)
                else:
                    ax.bar(k,y,.48,bottom=pos,color=col)
                    pos+=y
            if net: ax.scatter(k,v[c+' '+net],marker='D',c='black',s=10,zorder=4)
        if j==2: ax.axhline(v['C1 target line'],c='#666666',ls=':',lw=.8)
        ax.axhline(0,c='#969696',lw=.55)
        ax.set(xlim=(.55,2.45),ylim=ylim,xticks=[1,2],xticklabels=['1','2'])
        ax.grid(False)
        if i==0: ax.set_title(title+'\n'+unit,fontsize=9)
        if j==0: ax.set_ylabel({'C':'C · Pooled target','G':'G · Prescribed share','F':'F · Separate floors'}[family],fontsize=8.5)
        if i==2:
            handles=[plt.Rectangle((0,0),1,1,fc=col,label=label) for _,label,col in series]
            ax.legend(handles=handles,loc='upper left',bbox_to_anchor=(0,-.22),ncol=2,fontsize=6.3,frameon=False,handlelength=1)
for suffix in (1,2):
    ax=fig.add_subplot(grid[3,(suffix-1)*3:suffix*3])
    for i,fam in enumerate('CGF'):
        c=fam+str(suffix)
        if c=='G2':
            ax.axhspan(i-.31,i+.31,color='#EEEEEE');ax.text(.65,i,'Infeasible',ha='center',va='center');continue
        ft,m,b=[v[f'{c} d {cat}'] for cat in ('FT','methanol','withdrawal')]
        net=v[c+' d net increase']
        ax.barh(i,ft,.54,color='#DE9B64');ax.barh(i,m,.54,left=ft,color='#719DAA')
        if b: ax.barh(i,b,.54,left=ft+m-b,fc='white',ec='#DE9B64',hatch='///')
        ax.scatter(net,i,c='black',marker='D',s=16,zorder=5)
        ax.annotate(f'{net:.3f}',(net,i),xytext=(0,-11),textcoords='offset points',ha='center',va='top',fontsize=7)
        if b: ax.text(ft+m+.04,i,f'−{b:.3f}',va='center',fontsize=7)
    ax.set(yticks=range(3),yticklabels=[f'{x}{suffix}' for x in 'CGF'],xlim=(0,1.99),ylim=(2.62,-.5),xlabel='Biomass feed (EJ/year)')
    ax.grid(False)
    ax.set_title('d  Biomass account · '+('Bounded reduction' if suffix==1 else 'Reference fixed'),fontsize=8.6)
save(fig,3)