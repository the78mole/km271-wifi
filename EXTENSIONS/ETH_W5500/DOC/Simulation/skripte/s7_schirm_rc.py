#!/usr/bin/env python3
"""S7: Spannungsaufteilung zwischen C33 (1 nF/3 kV) und R24 (100 Ohm) zwischen Schirm (GNDPWR) und GND. Aufruf: s7_schirm_rc.py [zielordner]
Störquellen direkt auf den Schirm, GND liegt fest auf Erde (ungünstigster Fall). ESD: Ersatzschaltbild, auf den Strom nach IEC 61000-4-2 an 2 Ohm
abgeglichen (8 kV: 30 A Spitze, 16 A nach 30 ns, 8 A nach 60 ns). Streukapazität Schirm - GND 10 pF, Zuleitung 30 nH angenommen."""
import os, sys, subprocess, tempfile, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
C, R = 1e-9, 100.0; TAU = R * C
def gun(kv): v = kv * 1e3; return f"C1 a 0 150p ic={v}\nR1 a b 330\nL1 b s 2.5u\nC2 c 0 8p ic={v}\nR2 c d 220\nL2 d s 100n\n"
def exp(v, tr, tf, rs): return f"Vg g 0 EXP(0 {v} 0 {tr} {4*tr} {tf})\nRg g s {rs}\n"
Q = {'Stoß 1,2/50 µs, 2,1 kV, 42 Ω': (exp(2100, .4e-6, 68e-6, 42), '10n', '60u'), 'Stoß 1,2/50 µs, 1 kV, 2 Ω': (exp(1000, .4e-6, 68e-6, 2), '10n', '60u'),
     'Burst 5/50 ns, 1 kV, 50 Ω': (exp(1000, 2.2e-9, 65e-9, 50), '.05n', '1u'), 'ESD 8 kV Kontakt': (gun(8), '.02n', '1u'), 'ESD 15 kV Luft (wie Kontakt gerechnet)': (gun(15), '.02n', '1u')}
CLAMP = 'D1 q x DT\nD2 0 x DT\n.model DT D(BV=6.5 IBV=1m RS=0.3 CJO=1p TT=0)\n'   # bidirektionale ESD-Diode 5 V, 0,5 pF, zusammen 0,6 Ohm
def run(src, dt, T, r=R, cs=10e-12, extra=''):
    with tempfile.TemporaryDirectory() as d:
        f, o = os.path.join(d, 'c.cir'), os.path.join(d, 'o.txt')
        open(f, 'w').write(f"* s7\n{src}Cs s 0 {cs}\nLz s p 30n\nC33 p q {C}\nR24 q 0 {r}\n{extra}.tran {dt} {T} 0 {dt} uic\n.control\nrun\nwrdata {o} v(s) v(p)-v(q) v(q)\n.endc\n.end\n")
        p = subprocess.run(['ngspice', '-b', f], capture_output=True, text=True)
        if not os.path.exists(o): raise RuntimeError(p.stdout[-2000:])
        a = np.loadtxt(o); return a[:, 0], a[:, 1], a[:, 3], a[:, 5]
if __name__ == '__main__':
    print(f'50 Hz, 1500 V: an R24 {1500*2*np.pi*50*TAU*1e3:.0f} mV; |V_R| = |V_C| bei {1/(2*np.pi*TAU)/1e6:.2f} MHz')
    res = {}
    for r, x in ((100, ''), (100, CLAMP), (1e-3, '')):
        print('mit ESD-Diode über R24' if x else '')
        for k, (s, dt, T) in Q.items():
            t, vs, vc, vr = run(s, dt, T, r, extra=x); half = np.ptp(t[abs(vr) > abs(vr).max() / 2]) if r > 1 else 0
            if not x and r == 100: res[k] = (t, vs, vc, vr)
            if x: res['D', k] = (t, vs, vc, vr)
            print(f'R24 {r:>5g} | {k:42s} Schirm {abs(vs).max():6.0f} V  C33 {abs(vc).max():6.0f} V  R24 {abs(vr).max():6.0f} V  {(vr**2/r).max():8.0f} W  {np.sum(vr[1:]**2/r*np.diff(t))*1e6:7.1f} µJ  Halbwertszeit {half*1e9:6.1f} ns')
    plt.rcParams.update({'font.size': 9, 'axes.grid': True, 'grid.alpha': .3}); fig, ax = plt.subplots(1, 3, figsize=(16, 4.8), layout='constrained')
    f = np.logspace(1, 9, 400); w = 2j * np.pi * f * TAU; a = ax[0]
    a.semilogx(f, 100 * abs(w / (1 + w)), color='#d62728', label='R24'); a.semilogx(f, 100 * abs(1 / (1 + w)), color='#1f77b4', label='C33')
    a.axvline(1 / (2 * np.pi * TAU), color='k', ls='--', lw=1); a.text(2e6, 4, '1,6 MHz', fontsize=8); a.axvline(50, color='#777', ls=':'); a.text(60, 40, '50 Hz\n(Prüfspannung)', fontsize=8)
    a.set_xlabel('Frequenz / Hz'); a.set_ylabel('Anteil an der Spannung / %'); a.set_title('Sinus'); a.legend(loc='center right')
    tr = np.logspace(-10, -4, 400); a = ax[1]; vr = TAU / tr * (1 - np.exp(-tr / TAU))
    a.semilogx(tr * 1e9, 100 * vr, color='#d62728', label='R24, Spitze'); a.axhline(50, color='k', ls='--', lw=1)
    for x, n in ((.8, 'ESD'), (5, 'Burst'), (1200, 'Stoß 1,2/50')): y = 100 * TAU / (x * 1e-9) * (1 - np.exp(-x * 1e-9 / TAU)); a.plot(x, y, 'ko', ms=5); a.annotate(f'{n}\n{y:.0f} %', (x, y), textcoords='offset points', xytext=(6, -26 if y > 50 else 8), fontsize=8)
    a.set_xlabel('Anstiegszeit der Flanke / ns'); a.set_ylabel('Anteil von R24 an der Amplitude / %'); a.set_title('Lineare Flanke, danach konstant'); a.legend()
    a = ax[2]; t, vs, vc, vr = res['ESD 8 kV Kontakt']
    for y, c, n in ((vs, '#777', 'Schirm gegen GND'), (vr, '#d62728', 'R24'), (vc, '#1f77b4', 'C33')): a.plot(t * 1e9, y, color=c, label=f'{n}, max. {abs(y).max():.0f} V')
    t, vs, vc, vr = res['D', 'ESD 8 kV Kontakt']; a.plot(t * 1e9, vr, color='#2ca02c', label=f'R24 mit ESD-Diode parallel, max. {abs(vr).max():.0f} V')
    a.set_xlim(0, 200); a.set_xlabel('Zeit / ns'); a.set_ylabel('Spannung / V'); a.set_title('ESD 8 kV Kontakt direkt auf den Schirm'); a.legend()
    fig.savefig(os.path.join(OUT, '15_schirm_rc.png'), dpi=130)
