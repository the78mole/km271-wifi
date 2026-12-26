"""Auswertung der Ethernet-Paare zwischen TR1 und Buchse: Anpassung und Abstrahlung des Gegentaktsignals, aktuelles Layout (neu) gegen v0.2.1 (alt).
analyze_pair.py <rundir mit tx_neu, tx_neu_cab, tx_alt, .. rx_alt_cab> <outdir>"""
import sys, os, json, pickle, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
RUN, OUT = sys.argv[1:3]; plt.rcParams.update({'font.size': 10, 'axes.grid': True, 'grid.alpha': .3})
# 100BASE-TX: 2 V Spitze-Spitze an 100 Ohm, Grundwelle höchstens 31,25 MHz, Flanke 3 ns (kürzester Wert der Norm).
# Trapez mit Dauertakt als Obergrenze, das echte Signal ist verwürfelt und verteilt seine Energie.
VPP, F0, TR = 2.0, 31.25e6, 3e-9
def line(f): return 2 * VPP / np.pi * F0 / f * np.minimum(1, 0.8 / (np.pi * f * TR)) / np.sqrt(2)
db = lambda x: 20 * np.log10(np.maximum(x, 1e-30)); res = {}
fig, ax = plt.subplots(1, 3, figsize=(17, 5), layout='constrained')
for p, q in (('tx', '#d62728'), ('rx', '#1f77b4')):
    for v, st, nm in (('neu', '-', 'aktuell'), ('alt', '--', 'v0.2.1')):
        for c, a in (('_cab', ax[2]), ('', ax[1])):
            r = pickle.load(open(f'{RUN}/{p}_{v}{c}/result.pkl', 'rb')); f = np.asarray(r['ff_f']); m = f <= 920e6; f = f[m]
            E = np.sqrt(abs(r['E_theta']) ** 2 + abs(r['E_phi']) ** 2).reshape(len(m), -1).max(1)[m] / 10      # 10 m
            V1 = abs(r['aff1'][m]) * 100 ** .5                                 # Amplitude der vorlaufenden Welle an TR1
            D = db(E / V1 * line(f)) + 120; lim = np.where(f < 230e6, 30., 37.); k = np.argmin(lim - D)
            a.semilogx(f / 1e6, D, st, color=q, label=f'{p.upper()} {nm}')
            res[f'{p} {nm} {"mit" if c else "ohne"} Kabel'] = dict(Abstand=round(float((lim - D)[k]), 1), bei=float(f[k] / 1e6), Pfar_Prad=[round(float(x), 2) for x in (r['Pfar'] / r['Prad'])[m][[7, 14, 24, 40]]])
            if not c:
                ff = r['f']; s11, s21 = abs(r['b1'] / r['a1']), abs(r['b2'] / r['a1']); g = ff <= 100e6
                ax[0].plot(ff / 1e6, db(s11), st, color=q, label=f'{p.upper()} {nm}')
                res[f'{p} {nm} Anpassung bis 100 MHz'] = dict(S11_max=round(float(db(s11[g].max())), 1), S21_min=round(float(db(s21[g].min())), 2))
ax[0].set(xlabel='f / MHz', ylabel='S11 / dB (100 Ω)', title='Reflexion der Leitung TR1 bis Buchse', xlim=(0, 300), ylim=(-60, 0)); ax[0].legend()
for a, t in ((ax[1], 'ohne Kabel'), (ax[2], 'mit 1 m Kabel')):
    a.step(f / 1e6, lim, where='mid', color='k', label='CISPR 32 Klasse B, 10 m'); a.set(xlabel='f / MHz', ylabel='dBµV/m in 10 m, Hüllkurve', title=t, ylim=(-60, 50)); a.legend(fontsize=8)
fig.savefig(f'{OUT}/13_emv_ethernet_paare.png', dpi=120)
json.dump(res, open(f'{OUT}/emv_paare.json', 'w'), indent=1, ensure_ascii=False)
for k, v in res.items(): print(k, v)
