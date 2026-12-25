"""HF-Strom im Kupfer der Extension als Heatmap über dem Layout, aus Läufen mit model_eth.py --dump.
stromkarte.py <rundir mit eth_p1..p3> <pcb> <bild.png> <f1,f2 in MHz>
Zeilen: ohne R24 (0 Ohm) und mit R24 + D12, je Frequenz Ober- und Unterseite. Quelle: SCLK mit 8 MHz, 3,3 V, 3 ns, R48 22 Ohm.
Flächenstrom K = Sprung des tangentialen H-Felds über die Kupferlage."""
import sys, os, numpy as np, h5py, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.colors import LogNorm
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../skripte/gnd')]
import geo, abhilfe_eth as A
H = 1.545; ZL = {'F': H, 'B': 0.0}
def lade(d, f):
    """Flächenstrom je Lage [Lage][x/y, iy, ix] eines Laufs bei f (Hz)"""
    with h5py.File(f'{d}/Hf.h5', 'r') as h:
        x, y, z = (h['Mesh'][k][:] for k in 'xyz'); u = 1e3 if abs(x).max() < 1 else 1.0; x, y, z = x * u, y * u, z * u
        g = h['FieldData/FD']; fr = np.atleast_1d(g.attrs['frequency']); i = int(np.argmin(abs(fr - f))); assert abs(fr[i] - f) < 1e5
        F = g[f'f{i}'][:] if f'f{i}' in g else g[f'f{i}_real'][:] + 1j * g[f'f{i}_imag'][:]
        if F.shape[1:] == (len(x), len(y), len(z)): F = F.transpose(0, 3, 2, 1)           # auf [Komponente, z, y, x]
    K = {}
    for l, z0 in ZL.items():
        o, u_ = np.where(z > z0)[0][0], np.where(z < z0)[0][-1]; D = F[:, o] - F[:, u_]; K[l] = np.stack([-D[1], D[0]])   # K = ez x dH
    return x, y, K
def karte(run, f, R24, fc=8e6, R48=22, tr=3e-9, name='eth'):
    mp = A.run(run, name); i = int(np.argmin(abs(mp.f - f))); w = 2 * np.pi * f
    z33 = .03 + 1j * w * 1.5e-9 + 1 / (1j * w * 1e-9) + (1 / (1 / R24 + 1j * w * .5e-12) if R24 else 0)
    a = mp.solve(i, [1, 0, 0], [A.RT + R48, 1 / (1j * w * A.CIN), z33])[0]
    M = np.array([[r[f'aff{j}'][i] for r in mp.R] for j in (1, 2, 3)]); c = np.linalg.solve(M, a)        # Gewicht je Lauf
    q = 2 * A.V / np.pi * fc / f * min(1, .8 / (np.pi * f * tr)) / 2 ** .5; S = None
    for k, r in enumerate(mp.R):
        x, y, K = lade(f"{run}/{name}_p{r['port']}", f)
        S = {l: c[k] * q * K[l] for l in K} if S is None else {l: S[l] + c[k] * q * K[l] for l in K}
    t, p = mp.field(i, a); E = 20 * np.log10(np.sqrt(abs(t) ** 2 + abs(p) ** 2).max() / 10 * q) + 120
    return x, y, {l: np.sqrt((abs(S[l]) ** 2).sum(0)) for l in S}, E
def layout(ax, d, l):
    from shapely.geometry import LineString
    for e in d['edge']: ax.plot(*zip(*e), color='#fff', lw=1)
    for n, L, p in d['zones']:
        if L == l:
            for g in getattr(p, 'geoms', [p]):
                if g.geom_type == 'Polygon':
                    for r in (g.exterior, *g.interiors): ax.plot(*r.xy, color='#fff', lw=.6, alpha=.7)
    for n, L, p, q, w in d['tracks']:
        if L == l: ax.plot(*LineString([p[:2], q[:2]]).buffer(w / 2).exterior.xy, color='#5fd3e8', lw=.5, alpha=.75)
    for r, num, n, L, p, xy, th in d['pads']:
        if L == l: ax.plot(*p.exterior.xy, color='#5fd3e8', lw=.7, alpha=.9)
# Stellen, an denen der Strom der Resonanz sichtbar gebündelt ist (Lage, x, y)
STELLEN = {1: ('FB', 139.2, 108.1), 2: ('F', 170.5, 102.5), 3: ('F', 189.2, 101.2), 4: ('B', 173, 90.2), 5: ('F', 148.5, 92.3)}
if __name__ == '__main__':
    run, pcb, out = sys.argv[1:4]; fs = [float(v) * 1e6 for v in sys.argv[4].split(',')]; d = geo.load(pcb)
    plt.rcParams.update({'font.size': 9}); fig, ax = plt.subplots(2 * len(fs), 2, figsize=(16, 9.4 * len(fs)), layout='constrained', squeeze=False); r = 0
    M = {(f, R): karte(run, f, R) for f in fs for R in (0, 100)}; top = max(np.percentile(m[2]['F'], 99.7) for m in M.values()); nm = LogNorm(top / 100, top)
    for f in fs:
        for R in (0, 100):
            x, y, K, E = M[f, R]
            for a, l, s in zip(ax[r], 'FB', ('Oberseite', 'Unterseite, Durchsicht von oben')):
                im = a.pcolormesh(x, y, np.maximum(K[l], top / 100), norm=nm, cmap='inferno', shading='nearest', rasterized=True); layout(a, d, l)
                a.set_xlim(135.5, 197.2); a.set_ylim(111.5, 73); a.set_aspect('equal'); a.set_title(f"{f/1e6:.0f} MHz, {'mit R24 + D12' if R else 'ohne R24'}, {s} ({E:.0f} dBµV/m in 10 m)")
                for n in ('J1', 'U3', 'TR1', 'J2', 'J3'):
                    if n in d['refs']: a.text(d['refs'][n][0], d['refs'][n][1], n, color='w', fontsize=8, ha='center', va='center', bbox=dict(fc='#000a', ec='none', pad=1))
                for n, (L, X, Y) in STELLEN.items():
                    if l in L: a.text(X, Y, str(n), color='k', fontsize=10, weight='bold', ha='center', va='center', bbox=dict(boxstyle='circle', fc='#4dff88', ec='k'))
            r += 1
    fig.colorbar(im, ax=ax, shrink=.6, label='HF-Strom im Kupfer / A/m (SCLK 8 MHz, Oberwelle)'); fig.savefig(out, dpi=120)
