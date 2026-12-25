"""Auswertung der W5500-Läufe: Abstrahlung durch SCLK mit und ohne Netzwerkkabel, Varianten der Schirmanbindung C33.
analyze_eth.py <rundir mit eth_p1.. / eth_cab_p1..> <outdir>"""
import sys, os, json, pickle, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../../../../DOC/EMV-USB/sim'))
from post import MultiPort
RUN, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.size': 10, 'axes.grid': True, 'grid.alpha': .3})
FMAX = 920e6; FCLK = 20e6; V = 3.3; DUTY = 0.45; CIN = 5e-12
MP = {k: MultiPort([f'{RUN}/{p}_p{i}' for i in (1, 2, 3)], FMAX) for k, p in (('mit 1 m Kabel', 'eth_cab'), ('ohne Kabel', 'eth'))}
f = MP['ohne Kabel'].f; fM = f / 1e6; n = np.round(f / FCLK).astype(int)
def cap(C, L=1.5e-9, R=0.03): return lambda w: R + 1j * w * L + 1 / (1j * w * C)
C33 = {'C33 1 nF (bestückt)': cap(1e-9), 'C33 10 nF': cap(10e-9), 'C33 fehlt': lambda w: 1e6, 'direkt verbunden (0 Ω, nur zum Vergleich)': lambda w: 0.01 + 1j * w * 1e-9}
def line(tr): return np.abs(2 * V * DUTY * np.sinc(n * DUTY) * np.sinc(n * FCLK * tr / 0.8)) / np.sqrt(2)   # Trapez, 10-90 %, Effektivwert
def field(mp, z33, rs):
    """max. |E| in 10 m je 1 V am SCLK-Treiber (gleiche Einheit wie die Quelle)"""
    out = np.zeros(len(mp.f)); v3 = np.zeros(len(mp.f))
    for i, ff in enumerate(mp.f):
        w = 2 * np.pi * ff; a, b, U, I = mp.solve(i, [1, 0, 0], [rs, 1 / (1j * w * CIN), z33(w)])
        t, p = mp.field(i, a); out[i] = np.sqrt(abs(t) ** 2 + abs(p) ** 2).max() / 10; v3[i] = abs(U[2])
    return out, v3
db = lambda x: 20 * np.log10(np.maximum(x, 1e-30)) + 120
lim = np.where(f < 230e6, 30.0, 37.0); col = ['#1f77b4', '#2ca02c', '#d62728', '#7f7f7f']; res = {}
# 1 Übertragung je Schirmanbindung
fig, ax = plt.subplots(1, 2, figsize=(14, 5), sharey=True, layout='constrained')
for a, (k, mp) in zip(ax, MP.items()):
    for (c, z), q in zip(C33.items(), col): a.semilogx(fM, db(field(mp, z, 62)[0]), 'o-', ms=3, color=q, label=c)
    a.set_title(k); a.set_xlabel('f / MHz'); a.legend(fontsize=8)
ax[0].set_ylabel('max. E in 10 m, dBµV/m je 1 V an SCLK'); fig.savefig(f'{OUT}/11_emv_schirmanbindung.png', dpi=120)
# 2 Spektrum des 20-MHz-Takts
S = {'Treiber 40 Ω + R48 22 Ω, Flanke 3 ns': (62, 3e-9), 'wie oben, Flanke 1,5 ns': (62, 1.5e-9), 'ohne R48, Flanke 3 ns': (40, 3e-9)}
fig, ax = plt.subplots(1, 2, figsize=(14, 5), sharey=True, layout='constrained')
for a, (k, mp) in zip(ax, MP.items()):
    for (s, (rs, tr)), q in zip(S.items(), col):
        E = db(field(mp, C33['C33 1 nF (bestückt)'], rs)[0] * line(tr)); a.semilogx(fM, E, 'o', ms=4, color=q, label=s); m = np.argmin(lim - E)
        res[f'{k} | {s}'] = dict(Emax=round(float(E.max()), 1), bei=float(fM[E.argmax()]), Abstand=round(float((lim - E)[m]), 1), Abstand_bei=float(fM[m]))
    a.step(fM, lim, where='mid', color='k', lw=1, label='CISPR 32 Klasse B, 10 m'); a.set_title(k); a.set_xlabel('f / MHz'); a.legend(fontsize=8)
ax[0].set_ylabel('dBµV/m in 10 m'); ax[0].set_ylim(-60, 50); fig.savefig(f'{OUT}/12_emv_spektrum.png', dpi=120)
for k, mp in MP.items():
    for c, z in C33.items():
        E = db(field(mp, z, 62)[0] * line(3e-9)); m = np.argmin(lim - E)
        res[f'{k} | {c}'] = dict(Emax=round(float(E.max()), 1), bei=float(fM[E.argmax()]), Abstand=round(float((lim - E)[m]), 1), Abstand_bei=float(fM[m]))
    rec = max(np.max(abs(mp.S[:, i, j] - mp.S[:, j, i])) for i, j in ((0, 1), (0, 2), (1, 2))); res[f'{k} | Reziprozität max |Sij-Sji|'] = round(float(rec), 3)
    for r in mp.R: res[f"{k} | Port {r['port']} Pfar/Prad"] = [round(float(v), 2) for v in (r['Pfar'] / r['Prad'])[[1, 3, 7, 14, 24, 40]]]
# 3 Modell
from matplotlib.patches import Rectangle
G = pickle.load(open(f'{RUN}/eth_cab_p1/geom.pkl', 'rb')); fig, ax = plt.subplots(1, 2, figsize=(14, 4.6), layout='constrained')
for a, l, t in zip(ax, 'FB', ('Oberseite', 'Unterseite, Durchsicht von oben')):
    for p in G['gnd'][l]:
        for r_, c_ in ((p.exterior, '#8fbf8f'), *((i, 'white') for i in p.interiors)): a.fill(*r_.xy, color=c_, lw=0)
    for (ll, nn), cs in G['sigcells'].items():
        if ll == l:
            for i, j in cs: a.add_patch(Rectangle((G['x'][i], G['y'][j]), G['x'][i + 1] - G['x'][i], G['y'][j + 1] - G['y'][j], color={'SCLK': '#d62728', 'GNDPWR': '#1f77b4'}[nn], lw=0))
    a.plot(*G['board'].exterior.xy, 'k', lw=1); a.set_aspect('equal'); a.invert_yaxis(); a.set_title(t + ': GND grün, SCLK rot, Schirm (GNDPWR) blau')
    if l == 'F':
        for nm, p, q in G['ports'][1:]: a.plot((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 'k*', ms=9); a.annotate(nm, ((p[0] + q[0]) / 2, p[1] - 1), fontsize=8, ha='center')
fig.savefig(f'{OUT}/10_emv_modell.png', dpi=120)
json.dump(res, open(f'{OUT}/emv_kennwerte.json', 'w'), indent=1, ensure_ascii=False)
for k, v in res.items(): print(k, v)
