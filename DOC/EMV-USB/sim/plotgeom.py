"""Gerastertes Modell zeichnen (Kontrolle). plotgeom.py <geom.pkl> <out.png> [xmin xmax ymin ymax]"""
import sys, pickle, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP, Rectangle
d = pickle.load(open(sys.argv[1], 'rb')); x, y = d['x'], d['y']
lim = [float(v) for v in sys.argv[3:7]] if len(sys.argv) > 3 else None
fig, ax = plt.subplots(2, 1, figsize=(16, 10))
cols = {'DP': '#d62728', 'DM': '#1f77b4'}
for k, L in enumerate(('F.Cu', 'B.Cu')):
    A = ax[k]
    from raster import fracture
    for p in [q for pp in d["gnd"][L] for q in fracture(pp)]:
        A.add_patch(MP(np.array(p.exterior.coords), fc='#c8d5c8', ec='none'))
    for (LL, n), S in d['sigcells'].items():
        if LL != L: continue
        for i, j in S: A.add_patch(Rectangle((x[i], y[j]), x[i+1]-x[i], y[j+1]-y[j], fc=cols.get(n, '#2ca02c'), ec='none'))
    for nm, px, py in d['ports']: A.plot(px, py, 'k*', ms=10)
    bx = np.array(d['board'].exterior.coords); A.plot(bx[:, 0], bx[:, 1], 'k-', lw=.8)
    A.set_aspect('equal'); A.set_title(L + ' (gerastert; rot D+, blau D-, grün CP2102N-Stichleitungen, * Ports)')
    if lim: A.set_xlim(lim[0], lim[1]); A.set_ylim(lim[3], lim[2])
    else: A.set_xlim(70, 171); A.set_ylim(131, 89)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=90)
