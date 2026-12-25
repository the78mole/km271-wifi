#!/usr/bin/env python3
"""S4: Gleichtakt-Abschluss (Bob Smith) und Spannungsfestigkeit.
Gleichtaktpfad Kabel -> Mittelabgriffe/Paare -> R16 75 / R17 75 || R18+R19 / R20,R21 49R9 -> C28,C31,C32,C34 (4n7) -> GNDPWR
-> Leitung GNDPWR...C33 (ab v0.2.0 rund 25 mm, Schirm der Buchse rund 35 mm, ~30 nH angenommen) -> C33 1n/3kV -> R24 100 Ohm (1206) -> GND."""
import os, subprocess, tempfile, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
def net(c_bs=4.7e-9, c33=1e-9, l33=30e-9, esl=1e-9, r33=100):
    return f"""* CM
Rtx cm a1 75
Ctx a1 pw {c_bs}
Rrx cm a2 37.5
Crx a2 pw {c_bs}
Rb1 cm a3 49.9
Cb1 a3 pw {c_bs}
Rb2 cm a4 49.9
Cb2 a4 pw {c_bs}
Lpw pw p33 {l33}
C33 p33 e33 {c33}
Lesl e33 e34 {esl}
R24 e34 0 {r33}
"""
def run(cir):
    with tempfile.TemporaryDirectory() as d:
        out=os.path.join(d,'o.txt'); f=os.path.join(d,'c.cir'); open(f,'w').write(cir.replace('{OUT}',out))
        r=subprocess.run(['ngspice','-b',f],capture_output=True,text=True)
        if not os.path.exists(out): raise RuntimeError(r.stdout[-3000:])
        return np.loadtxt(out)
def zcm(**kw):
    a=run(net(**kw)+"""Vt cm 0 AC 1
.ac dec 80 1Meg 1G
.control
run
wrdata {OUT} i(Vt)
.endc
.end
""")
    f=a[:,0]; i=a[:,1]+1j*a[:,2]; return f,np.abs(1/i)
def surge(vpk=1000, **kw):
    # 1,2/50-us-Stoss, Leerlauf vpk, Quellimpedanz 42 Ohm (Kopplung symmetrische Leitungen)
    a=run(net(**kw)+f"""Vg g 0 EXP(0 {vpk} 0 0.4u 1u 68u)
Rg g cm 42
.tran 0.05u 200u
.control
run
wrdata {{OUT}} v(cm) v(a1)-v(pw) v(p33)-v(e33) v(e34)
.endc
.end
""")
    return a[:,0],a[:,1],a[:,3],a[:,5],a[:,7]
if __name__=='__main__':
    fig,ax=plt.subplots(1,2,figsize=(13,4.6))
    for kw,lab,col in (({},'v0.2.0: C33 1 nF + R24 100 Ω, ~30 nH','#d62728'),
                       ({'r33':1e-3},'dasselbe mit R24 = 0 Ω','#ff7f0e'),
                       ({'l33':45e-9,'r33':1e-3},'v0.1.0: C33 1 nF, ~45 nH','#7f7f7f')):
        f,z=zcm(**kw); ax[0].loglog(f/1e6,z,color=col,label=lab)
        for fx in (25e6,125e6,250e6): print(lab, fx/1e6,'MHz', round(float(np.interp(fx,f,z)),1),'Ohm')
    ax[0].axhline(150,color='k',ls='--',lw=1); ax[0].text(1.1,160,'Gleichtaktimpedanz Kabel ~150 Ω',fontsize=8)
    ax[0].set_xlabel('Frequenz [MHz]'); ax[0].set_ylabel('|Z| Gleichtakt → GND [Ω]'); ax[0].grid(alpha=.3,which='both'); ax[0].legend(fontsize=8)
    ax[0].set_title('Gleichtakt-Ableitung der Leitungsseite nach GND',fontsize=10)
    for vpk,kw,lab,col in ((1000,{},'1 kV','#d62728'),(2100,{},'2,1 kV (Spitze von 1,5 kVeff)','#ff7f0e')):
        t,vcm,vbs,v33,vr=surge(vpk,**kw)
        ax[1].plot(t*1e6,vbs,color=col,label=f'{lab}: C28 (4n7/1 kV), max {vbs.max():.0f} V'); ax[1].plot(t*1e6,v33,color=col,ls='--',label=f'{lab}: C33 (1n/3 kV), max {v33.max():.0f} V')
        print(lab,'Vcm max',vcm.max(),'V_C28 max',vbs.max(),'V_C33 max',v33.max(),'V_R24 max',vr.max(),'E_R24 mJ',1e3*np.sum(vr[1:]**2/100*np.diff(t)))
        ax[1].set_xlabel('Zeit [µs]'); ax[1].set_ylabel('Kondensatorspannung [V]'); ax[1].grid(alpha=.3); ax[1].legend(fontsize=7.5)
    ax[1].set_title('Gleichtakt-Stoß 1,2/50 µs auf dem Kabel (42 Ω)',fontsize=10); ax[1].set_xlim(0,200)
    fig.tight_layout(); fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','4_gleichtakt.png'),dpi=120)
