"""Heatmaps und Verlauf der Leitungsimpedanz. plot_zline.py <zline.pkl> <geom.pkl> <outdir>"""
import sys, pickle, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from raster import fracture
R = pickle.load(open(sys.argv[1], 'rb')); d = pickle.load(open(sys.argv[2], 'rb')); out = sys.argv[3]
x = np.array([r['x'] for r in R]); y = np.array([r['y'] for r in R])
fig, ax = plt.subplots(2, 1, figsize=(15, 9))
for A, key, lab, vr in ((ax[0], 'Zdiff', 'Z_diff / Ω (USB-Soll 90 Ω ±15 %)', (80, 180)), (ax[1], 'Zse', 'Z_single-ended / Ω (Soll 45 Ω)', (40, 120))):
    for L, colr in (('B.Cu', '#e4e4ee'), ('F.Cu', '#cfdccf')):
        for p in [q for pp in d['gnd'][L] for q in fracture(pp)]:
            A.add_patch(MP(np.array(p.exterior.coords), fc=colr, ec='none', alpha=.8 if L == 'F.Cu' else .6))
    v = np.array([r[key] for r in R])
    sc = A.scatter(x, y, c=v, cmap='turbo', vmin=vr[0], vmax=vr[1], s=28, edgecolors='none')
    plt.colorbar(sc, ax=A, label=lab, fraction=.025)
    bx = np.array(d['board'].exterior.coords); A.plot(bx[:, 0], bx[:, 1], 'k-', lw=.8)
    A.set_aspect('equal'); A.set_xlim(70, 152); A.set_ylim(112, 89)
    A.set_title(f'{key} entlang D+ (Punkte je 0,5 mm; grün = GND F.Cu, grau = GND B.Cu)')
plt.tight_layout(); plt.savefig(f'{out}/05_impedanz_heatmap.png', dpi=110); plt.close()
fig, ax = plt.subplots(figsize=(14, 5.5))
B = [r for r in R if r['layer'] == 'B.Cu']; F = [r for r in R if r['layer'] == 'F.Cu']
LB = B[0]['chainlen'] if B else 0.0; GAP = 4.7          # JP1-Brücke + ESP_USB+ auf B.Cu bis zum Via (nicht ausgewertet)
off = {'B.Cu': 0.0, 'F.Cu': LB + GAP}
for seg in (B, F):
    if not seg: continue
    st = np.array([r['s'] + off[r['layer']] for r in seg])
    for key, c in (('Zdiff', 'C0'), ('Zse', 'C1'), ('Zcm', 'C2')):
        ax.plot(st, [r[key] for r in seg], '.-', ms=3, color=c, label=key if seg is F else None)
    for r, si in zip(seg, st):
        if not r['ref']: ax.axvspan(si - .25, si + .25, color='r', alpha=.12, lw=0)
g0 = (B[-1]['s'] if B else 0) + .25; g1 = F[0]['s'] + off['F.Cu'] - .25
ax.axvspan(g0, g1, color='k', alpha=.07, hatch='//', lw=0)
ax.axvspan(0, 0, color='r', alpha=.12, label='keine GND-Fläche auf der Gegenlage unter D+')
ax.axhspan(76.5, 103.5, color='C0', alpha=.08, label='USB Zdiff 90 Ω ±15 %'); ax.axhline(90, color='C0', ls=':')
ax.axhline(45, color='C1', ls=':', lw=.8)
def mark(xx, txt):
    ax.annotate(txt, (xx, ax.get_ylim()[1]), xytext=(0, -2), textcoords='offset points', ha='center', va='top', fontsize=8, rotation=90, color='#444')
ax.set_ylim(20, 270)
def s_at(layer, cond):
    q = [r['s'] + off[layer] for r in R if r['layer'] == layer and cond(r)]
    return (min(q), max(q)) if q else None

u3 = s_at('B.Cu', lambda r: 93.2 < r['y'] < 96.2)
if u3: mark(sum(u3) / 2, 'U3 (TVS)')
mark((g0 + g1) / 2, 'JP1 / Lagenwechsel, D+ und D− nicht nebeneinander')
m = s_at('F.Cu', lambda r: 113.5 < r['x'] < 118.5)
if m: ax.axvspan(*m, color='C4', alpha=.08); mark(sum(m) / 2, 'D−-Mäander')
d1 = s_at('F.Cu', lambda r: 90.3 < r['x'] < 95 and r['y'] > 99)
if d1: mark(sum(d1) / 2, '45°')
d2 = s_at('F.Cu', lambda r: r['x'] > 139.8)
if d2: mark(sum(d2) / 2, '45° → R69')
ax.set_xlabel('Weg entlang D+ ab J2 / mm (B.Cu bis JP1, dann ESP_USB+ auf F.Cu bis R69)'); ax.set_ylabel('Ω')
ax.set_title('Leitungsimpedanz entlang der USB-Bahn (2D-Querschnitte alle 0,5 mm, εr 4,5)')
ax.legend(loc='lower right', fontsize=8, ncol=2); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig(f'{out}/06_impedanz_verlauf.png', dpi=110); plt.close()
for L in ('F.Cu', 'B.Cu'):
    Q = [r for r in R if r['layer'] == L]
    if not Q: continue
    for key in ('Zdiff', 'Zse', 'Zcm', 'Zodd', 'Zeven'):
        v = np.array([r[key] for r in Q]); print(L, key, f'median {np.median(v):.0f}  min {v.min():.0f}  max {v.max():.0f}')
    print(L, 'Anteil ohne Referenz darunter', np.mean([not r['ref'] for r in Q]).round(2), 'Länge', len(Q) * 0.5)
