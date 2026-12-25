#!/usr/bin/env python3
"""S2: 25-MHz-Quarz Y1 (C5444544, Daten wie C9006): Lastkapazität und Frequenzablage (Pulling).
df/f = C1/2 * (1/(C0+CLeff) - 1/(C0+CLspec)); CLeff = C7*C8/(C7+C8) + Cstray."""
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
XT={ # Name: (CL spec pF, C0 pF, C1 fF, Toleranz ppm, Stabilität ppm)  C0/C1 typische Werte der Bauform
 'C9006 3225, CL 12 pF':(12,1.5,4.5,10,20),
}
Cload=np.arange(8,33,1.0)
fig,ax=plt.subplots(1,2,figsize=(13,4.6))
for cs,ls in ((3.0,'-'),(5.0,'--')):
    for (k,(cl,c0,c1,tol,stab)),col in zip(XT.items(),('#1f77b4',)):
        cle=Cload/2+cs
        ppm=c1*1e-3/2*(1/(c0+cle)-1/(c0+cl))*1e6
        ax[0].plot(Cload,ppm,ls,color=col,label=f'{k}' if cs==3 else None)
ax[0].axvline(15,color='k',lw=1,ls=':'); ax[0].text(15.3,-55,'Bestückt: C7 = C8 = 15 pF',fontsize=8)
ax[0].axhspan(-50,50,color='#2ca02c',alpha=0.07); ax[0].text(25,42,'IEEE 802.3: ±50 ppm gesamt',fontsize=8,color='#2ca02c')
ax[0].set_ylim(-60,120); ax[0].set_xlabel('C7 = C8 [pF]'); ax[0].set_ylabel('Abweichung durch Lastfehlanpassung [ppm]')
ax[0].set_title('Ziehen der Frequenz (durchgezogen: Cstray 3 pF, gestrichelt: 5 pF)',fontsize=10); ax[0].grid(alpha=.3); ax[0].legend(fontsize=8)
# Budget-Balken bei Ist-Bestückung bzw. optimierter Bestückung
rows=[]
labels=[];vals=[]
for k,(cl,c0,c1,tol,stab) in XT.items():
    for c in (12,15,18):
        cle=c/2+4.0; pull=c1*1e-3/2*(1/(c0+cle)-1/(c0+cl))*1e6
        labels.append(f"C7 = C8 = {c} pF"); vals.append((abs(pull),tol,stab,5))
        rows.append((k,c,round(pull,1),tol,stab,round(abs(pull)+tol+stab+5,1)))
v=np.array(vals); x=np.arange(len(v)); bot=np.zeros(len(v))
for i,(lab,col) in enumerate(zip(('Lastfehlanpassung','Toleranz 25 °C','Temperatur','Alterung (5 J.)'),('#d62728','#1f77b4','#ff7f0e','#7f7f7f'))):
    ax[1].bar(x,v[:,i],bottom=bot,color=col,label=lab); bot+=v[:,i]
ax[1].axhline(50,color='k',ls='--',lw=1); ax[1].text(-0.4,51,'±50 ppm',fontsize=8)
ax[1].set_xticks(x); ax[1].set_xticklabels(labels,fontsize=9); ax[1].set_ylabel('|ppm| (Worst Case)'); ax[1].legend(fontsize=8); ax[1].grid(alpha=.3,axis='y')
ax[1].set_title('Fehlerbudget (Cstray 4 pF)',fontsize=10)
fig.tight_layout(); fig.savefig(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'..','2_quarz.png'),dpi=120)
for r in rows: print(r)
