#!/usr/bin/env python3
"""S6: SPI zwischen ESP32-S3 (KM271-WiFi) und W5500 (Extension) mit verschiedenen Serienwiderständen R45 bis R48.
Kette je Leitung: Treiber (Flanke, Innenwiderstand) - Leitung - R - Leitung - J7/J1 - Leitung - Empfänger. Längen aus den .kicad_pcb.
Prüft Pegel, Takt-High/Low, Setup/Hold von MOSI und den Rückweg von MISO gegen die Datenblätter (SPI-Modus 0).
s6_spi.py <zielordner>"""
import os, sys, subprocess, tempfile, numpy as np, matplotlib
from concurrent.futures import ThreadPoolExecutor
matplotlib.use('Agg'); import matplotlib.pyplot as plt
Z0, TD = 95.0, 5.9e-3                                 # Ohm, ns/mm: 0,2 mm Leitung, 1,545 mm FR4, GND daneben (geschätzt)
CJ, CV, CR = 1.5e-12, 0.4e-12, 0.3e-12                # J7+J1, je Via-Paar, Pads von R (geschätzt)
VDD = 3.3
LEN = {'SCLK': (26.1, 8.6, 27.4), 'MOSI': (24.3, 9.0, 23.6), 'MISO': (27.9, 10.7, 22.9), 'nCS': (21.7, 8.7, 22.7)}   # ESP-R, R-J7, J1-U3 in mm
CESP = 2e-12                                          # Datenblatt ESP32-S3
W = dict(VIH=2.0, VIL=0.8, TWH=6, TWL=6, TDS=3, TDH=3, TOV=5, TCSS=5)     # W5500 Datenblatt 1.1.0, V und ns
E = dict(VIH=.75 * VDD, VIL=.25 * VDD)                # ESP32-S3 Datenblatt
# Treiberwiderstände: ESP32-S3 40 mA/28 mA bei Stufe 3 -> rund 17 Ohm, Vorgabe Stufe 2 rund doppelt. W5500 aus VOH/VOL bei IOH/IOL (typ. 33, max. 72 Ohm)
CASE = {'typisch': dict(resp=40, rw=33, cw=5e-12, tr=3.0, din=0), 'ungünstig': dict(resp=60, rw=72, cw=10e-12, tr=5.0, din=25)}
# din: Eingangsverzögerung des ESP32-S3 über die GPIO-Matrix (Annahme 25 ns wie beim ESP32; Pins 10 bis 13 mit SPI2 lägen direkt am IO-MUX)
def spice(net, R, c, T):
    """Eine Taktperiode als Rechteck, Rückgabe Zeit in ns, Spannung am Empfänger (steigende Flanke bei 0)"""
    a, b, e = LEN[net]; back = net == 'MISO'; seg = [a, b, e]
    rs, c0, c1 = (c['rw'], c['cw'], CESP) if back else (c['resp'], CESP, c['cw'])
    l1, l2, l3 = seg; tr = c['tr'] / .8; g = lambda n, p, q, l: f'T{n} {p} 0 {q} 0 Z0={Z0} TD={l * TD}n'
    s = ['* spi', f'V1 s 0 PULSE(0 {VDD} 1n {tr}n {tr}n {T / 2 - tr}n {T}n)', f'Rs s x {rs}', f'Cs x 0 {c0}']
    if back: s += [g(3, 'x', 'j', l3), f'Cj j 0 {CJ}', g(2, 'j', 'r1', l2), f'Cr r1 0 {CR}', f'R r1 r2 {R}', g(1, 'r2', 'y', l1)]
    else: s += [g(1, 'x', 'r1', l1), f'Cr r1 0 {CR}', f'R r1 r2 {R}', g(2, 'r2', 'j', l2), f'Cj j 0 {CJ + CV}', g(3, 'j', 'y', l3)]
    s += [f'Cy y 0 {c1}', 'Rp y 0 1e6', f'.tran 0.02n {3 * T}n {T}n 0.02n', '.control', 'run', 'wrdata {OUT} v(y)', '.endc', '.end']
    with tempfile.TemporaryDirectory() as d:
        o = f'{d}/o.txt'; open(f'{d}/c.cir', 'w').write('\n'.join(s).replace('{OUT}', o)); r = subprocess.run(['ngspice', '-b', f'{d}/c.cir'], capture_output=True, text=True)
        if not os.path.exists(o): raise RuntimeError(r.stdout[-2000:] + r.stderr[-2000:])
        v = np.loadtxt(o)
    return v[:, 0] * 1e9 - T - 1 - tr / 2, v[:, 1]            # 0 = Mitte der Treiberflanke
def edges(t, v, T, lo, hi):
    """Spätester Zeitpunkt über hi / unter lo nach der jeweiligen Flanke, frühester über lo / unter hi, dazu High- und Low-Zeit und Überschwingen"""
    w = lambda a, b: (t >= a) & (t < b); r, f = w(-2, T / 2 - 2), w(T / 2 - 2, T - 2); n = w(T - 2, 1.5 * T - 2)
    def first(m, cond): k = np.flatnonzero(m & cond); return t[k[0]] if len(k) else np.nan
    def last(m, cond): k = np.flatnonzero(m & cond); return t[k[-1]] if len(k) else -2.0
    if v[r].max() < hi or v[f].min() > lo: return None
    rl, re = last(r, v < hi), first(r, v > lo); fl, fe = last(f, v > lo) - T / 2, first(f, v < hi) - T / 2
    return dict(rl=rl, re=re, fl=fl, fe=fe, high=T / 2 + fe - rl, low=T / 2 + first(n, v > lo) - T - fl, tr=first(r, v > .8 * VDD) - first(r, v > .2 * VDD), over=v[r].max() - VDD)
def check(R, fc, cn):
    c = CASE[cn]; T = 1e3 / fc; o = {}
    s, m, i = (edges(*spice(n, R, c, T), T, *((E['VIL'], E['VIH']) if n == 'MISO' else (W['VIL'], W['VIH']))) for n in ('SCLK', 'MOSI', 'MISO'))
    if not (s and m and i): return dict(pegel=False, reserve=-99.)
    o['high'], o['low'] = s['high'], s['low']; o['tr'], o['over'] = s['tr'], s['over']
    o['setup'] = T / 2 + s['re'] - max(m['rl'], m['fl'])           # MOSI wechselt mit der fallenden Taktflanke, Übernahme mit der steigenden
    o['hold'] = T / 2 + min(m['re'], m['fe']) - s['rl']
    o['miso'] = T / 2 - (s['fl'] + W['TOV'] + max(i['rl'], i['fl']) + c['din'])     # Rest bis zur Abtastung im ESP32-S3
    o['reserve'] = min(o['high'] - W['TWH'], o['low'] - W['TWL'], o['setup'] - W['TDS'], o['hold'] - W['TDH'], o['miso']); o['pegel'] = True
    return o
if __name__ == '__main__':
    OUT = sys.argv[1]; RR = (0, 22, 47, 68, 100, 150, 220, 330, 470); FF = (8.0, 20.0, 26.67, 33.3)
    jobs = [(R, f, c) for c in CASE for f in FF for R in RR]
    with ThreadPoolExecutor(4) as ex: res = dict(zip(jobs, ex.map(lambda j: check(*j), jobs)))
    for c in CASE:
        for f in FF:
            print(f'--- {c}, {f} MHz: R | Anstieg 20-80 | Überschwingen | High/Low | Setup/Hold MOSI | MISO-Rest | Reserve')
            for R in RR:
                r = res[R, f, c]; print(f'{R:4d}', 'Pegel nicht erreicht' if not r['pegel'] else f"{r['tr']:5.1f} ns {r['over']:5.2f} V  {r['high']:5.1f}/{r['low']:5.1f}  {r['setup']:5.1f}/{r['hold']:5.1f}  {r['miso']:6.1f}  -> {r['reserve']:6.1f} ns")
    col = {22: '#7f7f7f', 100: '#1f77b4', 220: '#2ca02c', 470: '#d62728'}
    plt.rcParams.update({'font.size': 10, 'axes.grid': True, 'grid.alpha': .3}); fig, ax = plt.subplots(1, 3, figsize=(17, 4.8), layout='constrained')
    for a, f in zip(ax, (8.0, 26.67)):
        T = 1e3 / f
        for R, q in col.items(): t, v = spice('SCLK', R, CASE['ungünstig'], T); k = (t > -5) & (t < T + 5); a.plot(t[k], v[k], color=q, label=f'R48 = {R} Ω')
        a.axhline(W['VIH'], color='k', ls='--', lw=1); a.axhline(W['VIL'], color='k', ls='--', lw=1); a.text(T + 4, W['VIH'] + .05, 'VIH 2,0 V', ha='right', fontsize=8); a.text(T + 4, W['VIL'] - .17, 'VIL 0,8 V', ha='right', fontsize=8)
        a.set(xlabel='t / ns', ylabel='SCLK am W5500 / V', title=f'{f:g} MHz, ungünstiger Fall'.replace('.', ',')); a.legend(fontsize=8, loc='upper right')
    for c, ls in (('typisch', '--'), ('ungünstig', '-')):
        for f, q in ((8.0, '#1f77b4'), (20.0, '#2ca02c'), (26.67, '#d62728')):
            ax[2].plot(RR, [max(res[R, f, c]['reserve'], -40) for R in RR], 'o', ls=ls, ms=4, color=q, label=f'{f:g} MHz, {c}'.replace('.', ','))
    ax[2].axhline(0, color='k', lw=1); ax[2].set(xlabel='R45 bis R48 / Ω', ylabel='kleinste Zeitreserve / ns', title='Reserve gegen alle Zeiten beider Datenblätter'); ax[2].set_ylim(-30, 95); ax[2].legend(fontsize=8, loc='upper right', ncol=2)
    fig.savefig(f'{OUT}/14_spi_serienwiderstand.png', dpi=130)
