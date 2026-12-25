#!/usr/bin/env python3
"""S1: Versorgung der ETH-Extension ab v0.2.0: +3,3 V fest vom Schaltregler des Hauptboards (J7.2).
Verhaltensmodelle wie DOC/Power-Analysis/sim.py (km271-wifi)."""
import os, subprocess, tempfile, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
V0=5.0; I_BASE=0.060; I_STEP=0.400; I_W5500=0.150
T_ON,T_OFF,T_END,TR=1e-3,6e-3,9e-3,1e-6
def src(v0,ri): return f"V0 v0 0 {v0}\nRi v0 slot {ri}\n"
def load(node,ib,istep,name='ld'):
    return (f"V{name} {node} i{name} 0\nI{name} i{name} 0 PWL(0 {ib} {T_ON} {ib} {T_ON+TR} {ib+istep} {T_OFF} {ib+istep} {T_OFF+TR} {ib} {T_END} {ib})\n")
BUCK="""D9  slot in5 DSCH
.model DSCH D(IS=2e-4 N=1.74 RS=0.2 CJO=50p)
C7  in5 c7n 220u
R7  c7n 0 25m
C28 in5 0 6.5u
Cin in5 0 2.0u
Iq  in5 0 1m
Bvi 0 vi I = 8.9e5*(3.3 - V(o3)) - 1e3*max(V(vi)-1.5,0) - 1e3*min(V(vi),0)
Cvi vi 0 1
Bicmd icmd 0 V = min(max(47*(3.3-V(o3)) + V(vi), 0), 1.5)
Bsw sw 0 V = min(max(V(o3) + 0.35*I(Vsen) + 3*(V(icmd)-I(Vsen)), 0), V(in5))
Vsen sw swa 0
Rc  swa lx 0.35
L1  lx o3 2.2u
Bin in5 0 I = V(sw)*I(Vsen)/max(V(in5),0.5) + 0.025/max(V(in5),0.5)
C8  o3 c8n 220u
R8  c8n 0 25m
Cout o3 0 31u
"""
def variantA(ri):
    # W5500 haengt an +3V3 des Hauptboards (J7.2), 2 Kontakte ~ 20 mOhm
    return f"""* A
{src(V0,ri)}{BUCK}
Rj7 o3 e3 0.03
Ce3 e3 0 22u
{load('o3',I_BASE,I_STEP,'ld')}{load('e3',I_W5500,0,'w')}
.ic V(o3)=3.3 V(e3)=3.3 V(in5)={V0-ri*0.15-0.3:.3f} V(vi)=0.25 V(icmd)=0.25
.tran 0.5u {T_END} 0 0.5u uic
.control
run
wrdata {{OUT}} V(slot) V(in5) V(o3) V(e3) I(V0)
.endc
.end
"""
def run(net):
    with tempfile.TemporaryDirectory() as d:
        out=os.path.join(d,'o.txt'); cir=os.path.join(d,'c.cir'); open(cir,'w').write(net.replace('{OUT}',out))
        r=subprocess.run(['ngspice','-b',cir],capture_output=True,text=True)
        if not os.path.exists(out): raise RuntimeError(r.stdout[-2000:]+r.stderr[-2000:])
        a=np.loadtxt(out)
    return a[:,0],a[:,1::2]
def plot_case(ax,t,c,title):
    tm=t*1e3
    ax.plot(tm,c[:,0],label='Steckplatz (nach Ri)',color='#1f77b4')
    ax.plot(tm,c[:,1],label='+5V Hauptboard (nach D9)',color='#ff7f0e')
    ax.plot(tm,c[:,2],label='+3V3 ESP32-S3',color='#2ca02c',lw=1.5)
    ax.plot(tm,c[:,3],label='+3V3 W5500 (Extension)',color='#9467bd',lw=2,ls='--')
    ax.axhline(2.97,color='#d62728',ls=':',lw=1); ax.text(tm[-1],2.99,'W5500 min. 2,97 V',ha='right',fontsize=8,color='#d62728')
    ax.set_ylim(2.6,5.2); ax.grid(alpha=.3); ax.set_title(title,fontsize=10); ax.set_ylabel('V')
if __name__=='__main__':
    HERE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
    fig,axs=plt.subplots(1,2,figsize=(13,4.6),layout='constrained')
    t,c=run(variantA(1.0)); plot_case(axs[0],t,c,'Lastsprung des ESP32 60 → 460 mA, W5500 150 mA, Ri = 1 Ω')
    axs[0].legend(fontsize=8,loc='center right'); axs[0].set_xlabel('Zeit [ms]')
    m=t>T_ON; print('min',c[m,:].min(axis=0)[:4],'I0max',-c[:,4].min())
    ris=np.round(np.arange(0.5,5.01,0.25),2); A=[];E=[];I=[]
    for ri in ris:
        t,c=run(variantA(ri)); m=t>T_ON; A.append(c[m,2].min()); E.append(c[m,3].min()); I.append(-c[m,4].min())
        print(f'{ri:4.2f} {A[-1]:.3f}/{E[-1]:.3f} V {I[-1]*1e3:.0f} mA')
    ax=axs[1]; ax.plot(ris,E,'o-',ms=3,label='+3V3 W5500 (min.)',color='#9467bd'); ax.plot(ris,A,'--',label='+3V3 ESP32 (min.)',color='#2ca02c')
    ax.axhline(2.97,color='#d62728',ls=':',lw=1); ax.text(5,2.98,'W5500 min. 2,97 V',ha='right',fontsize=8,color='#d62728')
    ax.set_xlabel('Innenwiderstand der Buderus-5-V Ri [Ω]'); ax.set_ylabel('min. Spannung [V]'); ax.grid(alpha=.3); ax.legend(fontsize=8); ax.set_title('Tiefste Spannung während des Lastsprungs',fontsize=10)
    fig.savefig(os.path.join(HERE,'1_versorgung.png'),dpi=120)
