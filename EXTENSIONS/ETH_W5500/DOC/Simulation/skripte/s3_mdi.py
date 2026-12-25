#!/usr/bin/env python3
"""S3: MDI-Frontend W5500 – Rückflussdämpfung (Return Loss) TX/RX an der RJ45 und TX-Amplitude.
Werte aus der Netzliste: TX R5/R6 33 R, R13/R14 49R9 nach 3V3A, R15 10 R + C22 22n am TD-Mittelabgriff;
RX R7/R8 33 R, C20/C21 6n8, R11/R12 82 R auf C_RD (C18 10n), Leitungsseite R18/R19 150 R auf C31 4n7 (+R17 75 R vom CT).
Übertrager 1:1, 350 uH (OCL), Streuinduktivität 0,15 uH als Pi-Glied mit 2 x 7,5 pF (Z0 ~ 100 Ohm, angenommen).
TVS D11 (ULC0524P) ist mit 0,5 pF je Leitung in den Eingangskapazitäten enthalten."""
import os, subprocess, tempfile, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
def xfmr(name,a,ct,b,A,CT,B,lm=350e-6,llk=0.15e-6,cw=7.5e-12):
    h=lm/4
    return f"""L{name}p1 {a} {ct} {h}
L{name}p2 {ct} {b} {h}
L{name}s1 {name}sa {CT} {h}
L{name}s2 {CT} {name}sb {h}
K{name}1 L{name}p1 L{name}p2 0.9999
K{name}2 L{name}p1 L{name}s1 0.9999
K{name}3 L{name}p1 L{name}s2 0.9999
K{name}4 L{name}p2 L{name}s1 0.9999
K{name}5 L{name}p2 L{name}s2 0.9999
K{name}6 L{name}s1 L{name}s2 0.9999
L{name}k1 {name}sa {A} {llk/2}
L{name}k2 {name}sb {B} {llk/2}
C{name}w {A} {B} {cw}
C{name}v {a} {b} {cw}
"""
def tx_net(with_series=True):
    rs = 33 if with_series else 1e-3
    return f"""* TX
V3a vdd 0 0
R6 txp tdp {rs}
R5 txn tdn {rs}
R14 tdp vdd 49.9
R13 tdn vdd 49.9
R15 ctd vdd 10
C22 ctd 0 22n
Cpp txp 0 4.5p
Cpn txn 0 4.5p
{xfmr('T','tdp','ctd','tdn','lp','ctl','ln')}
R16 ctl c28 75
C28 c28 0 4.7n
"""
def rx_net(with_150=True):
    r=150 if with_150 else 1e9
    return f"""* RX
R8 rxp ip 33
R7 rxn in 33
Cip ip 0 5.5p
Cin in 0 5.5p
R11 rdpp crd 82
R12 rdnn crd 82
C18 crd 0 10n
C20 rdpp rdp 6.8n
C21 rdnn rdn 6.8n
{xfmr('R','rdp','crd','rdn','lp','ctl','ln')}
R18 lp n31 {r}
R19 ln n31 {r}
R17 ctl n31 75
C31 n31 0 4.7n
"""
def rl(net):
    cir=net+"""
Vs s 0 AC 0.5
Vs2 s2 0 AC 0.5 180
Rs s lpp 50
Rs2 lnn s2 50
Vsp lpp lp 0
Vsn lnn ln 0
.ac dec 60 300k 200Meg
.control
run
wrdata {OUT} v(lp)-v(ln) i(Vsp)
.endc
.end
"""
    with tempfile.TemporaryDirectory() as d:
        out=os.path.join(d,'o.txt'); f=os.path.join(d,'c.cir'); open(f,'w').write(cir.replace('{OUT}',out))
        r=subprocess.run(['ngspice','-b',f],capture_output=True,text=True)
        if not os.path.exists(out): raise RuntimeError(r.stdout[-3000:])
        a=np.loadtxt(out)
    fr=a[:,0]; v=a[:,1]+1j*a[:,2]; i=a[:,4]+1j*a[:,5]
    z=v/i; g=(z-100)/(z+100)
    return fr, -20*np.log10(np.abs(g)), z
def mask(f):
    m=np.full_like(f,np.nan); s=(f>=2e6)&(f<=30e6); m[s]=16
    s=(f>30e6)&(f<=80e6); m[s]=np.maximum(16-20*np.log10(f[s]/30e6),10)
    return m
if __name__=='__main__':
    fig,ax=plt.subplots(1,2,figsize=(13,4.6))
    for net,lab,col,ls in ((rx_net(True),'RX (mit R18/R19 150 Ω)','#2ca02c','-'),(rx_net(False),'RX ohne R18/R19','#2ca02c',':')):
        f,R,z=rl(net); ax[0].semilogx(f/1e6,R,ls,color=col,label=lab)
        i=np.argmin(abs(f-10e6)); print(lab,'Z@10MHz',z[i], 'RL',R[i], 'minRL 2-80M', R[(f>2e6)&(f<80e6)].min())
    for net,lab,col,ls in ((tx_net(True),'TX (Sender hochohmig)','#1f77b4','-'),):
        f,R,z=rl(net); ax[0].semilogx(f/1e6,R,ls,color=col,label=lab)
        i=np.argmin(abs(f-10e6)); print(lab,'Z@10MHz',z[i], 'RL',R[i], 'minRL 2-80M', R[(f>2e6)&(f<80e6)].min())
    ax[0].semilogx(f/1e6,mask(f),'k--',lw=1.2,label='IEEE 802.3 Grenze (100BASE-TX)')
    ax[0].set_xlim(0.3,200); ax[0].set_ylim(0,45); ax[0].set_xlabel('Frequenz [MHz]'); ax[0].set_ylabel('Rückflussdämpfung [dB]')
    ax[0].grid(alpha=.3,which='both'); ax[0].legend(fontsize=8); ax[0].set_title('Anpassung an 100-Ω-Kabel (RJ45-Seite)',fontsize=10)
    # TX-Amplitude vs EXRES
    R=np.linspace(11.5,13.0,61); amp=1000*12.4/R
    ax[1].plot(R,amp,color='#1f77b4',label='Nennwert (∝ 1/R_EXRES)')
    ax[1].fill_between(R,amp*0.97,amp*1.03,color='#1f77b4',alpha=0.15,label='± 3 % Chip/Übertrager')
    ax[1].axhspan(950,1050,color='#2ca02c',alpha=0.08); ax[1].axhline(950,color='#2ca02c',lw=1); ax[1].axhline(1050,color='#2ca02c',lw=1)
    ax[1].text(11.55,1053,'IEEE: 950–1050 mV',fontsize=8,color='#2ca02c')
    for r,l in ((12.4,'12,4 kΩ (Ext. C22865)'),(12.0,'12 kΩ (Basic C22790)')):
        ax[1].axvline(r,color='k',ls=':',lw=1); ax[1].text(r+0.02,890,l,fontsize=8,rotation=90)
    ax[1].set_xlabel('R4 (EXRES1) [kΩ]'); ax[1].set_ylabel('TX-Spitzenamplitude differentiell [mV]'); ax[1].set_ylim(880,1120); ax[1].grid(alpha=.3); ax[1].legend(fontsize=8,loc='upper right')
    ax[1].set_title('TX-Amplitude in Abhängigkeit von R4 (Skalierung)',fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','3_ethernet_abschluss.png'),dpi=120)
