"""3D-Orientierung zur Abstrahlcharakteristik: Platine im Modell-Koordinatensystem, θ/φ-Definition, 3D-Keulen.
pattern3d.py <rundir> <geom.pkl> <outdir>"""
import sys, os, pickle, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post import MultiPort
RUN, GEOM, OUT = sys.argv[1:4]
mp = MultiPort([f'{RUN}/e4.5_t0.02_p{p}' for p in (1, 2, 3, 4)], 920e6)
d = pickle.load(open(GEOM, 'rb'))
bx = np.array(d['board'].exterior.coords)
cx, cy = (bx[:, 0].min() + bx[:, 0].max()) / 2, (bx[:, 1].min() + bx[:, 1].max()) / 2
H = 1.51
th = np.radians(mp.theta); ph = np.radians(np.r_[mp.phi, 360.0])

def field_mode(mode, fi):
    Vs = np.zeros(4, complex)
    if mode == 'DM': Vs[2], Vs[3] = 0.5, -0.5
    else: Vs[2], Vs[3] = 1.0, 1.0
    a, b, V, I = mp.solve(fi, Vs, np.full(4, 50.0))
    Et, Ep = mp.field(fi, a)
    E = np.sqrt(abs(Et) ** 2 + abs(Ep) ** 2)
    return np.c_[E, E[:, :1]]          # φ = 360° schließen

def board(ax, z0=0.0, alpha=.9):
    ax.add_collection3d(Poly3DCollection([[(x - cx, y - cy, z0) for x, y in bx]], fc='#2e7d32', ec='k', lw=.6, alpha=alpha))
    for hole in d.get('holes', []):
        hb = np.array(hole.exterior.coords)
        ax.add_collection3d(Poly3DCollection([[(x - cx, y - cy, z0 + .05) for x, y in hb]], fc='white', ec='k', lw=.4))
    for (L, n), S in d['sigcells'].items():
        if n not in ('DP', 'DM') or L != 'F.Cu': continue
        xs = [(d['x'][i] + d['x'][i + 1]) / 2 - cx for i, j in S]; ys = [(d['y'][j] + d['y'][j + 1]) / 2 - cy for i, j in S]
        ax.scatter(xs, ys, z0 + .3, s=.6, c='#ffeb3b' if n == 'DP' else '#ffb300', depthshade=False)
    # Modul U1 und Stecker J2
    def box(x0, y0, x1, y1, h, col):
        for zz in (z0 + h,):
            ax.add_collection3d(Poly3DCollection([[(x0 - cx, y0 - cy, zz), (x1 - cx, y0 - cy, zz), (x1 - cx, y1 - cy, zz), (x0 - cx, y1 - cy, zz)]], fc=col, ec='k', lw=.4, alpha=.95))
    box(147.6, 84.1, 165.6, 109.6, 3.1, '#9e9e9e')            # ESP32-S3-WROOM (Antenne ragt über die Kante)
    box(74.4, 90.0, 82.2, 99.3, 4.0, '#bdbdbd')               # J2 Mini-USB
    ax.text(156 - cx, 97 - cy, z0 + 9, 'U1 ESP32-S3', fontsize=7, ha='center')
    ax.text(78 - cx, 90 - cy, z0 + 9, 'J2 USB', fontsize=7, ha='center')
    ax.text(100 - cx, 131 - cy, z0, 'J1 (Steckzunge)', fontsize=7, ha='center')

# ---------- Bild 1: Orientierung
fig = plt.figure(figsize=(15, 10))
ax = fig.add_subplot(2, 3, (1, 4), projection='3d')
board(ax)
R = 60
for v, lab, col in (((1, 0, 0), '+x  (φ=0°)', 'r'), ((0, 1, 0), '+y  (φ=90°)', 'g'), ((0, 0, 1), '+z  (θ=0°)\nBestückseite F.Cu', 'b')):
    ax.quiver(0, 0, 0, *(np.array(v) * R), color=col, lw=2, arrow_length_ratio=.08)
    ax.text(*(np.array(v) * R * 1.12), lab, color=col, fontsize=9)
# θ- und φ-Bogen
t = np.linspace(0, np.pi / 4, 30); r = 40
ax.plot(r * np.sin(t) * np.cos(np.pi / 6), r * np.sin(t) * np.sin(np.pi / 6), r * np.cos(t), 'k-', lw=1)
ax.text(r * .3, r * .15, r * 1.0, 'θ', fontsize=12)
p = np.linspace(0, np.pi / 6, 30); ax.plot(r * np.cos(p), r * np.sin(p), 0 * p, 'k-', lw=1); ax.text(r * 1.02, r * .25, 0, 'φ', fontsize=12)
ax.plot([0, 55 * np.sin(np.pi / 4) * np.cos(np.pi / 6)], [0, 55 * np.sin(np.pi / 4) * np.sin(np.pi / 6)], [0, 55 * np.cos(np.pi / 4)], 'k--', lw=.8)
ax.set_xlim(-60, 60); ax.set_ylim(-60, 60); ax.set_zlim(-60, 60); ax.set_box_aspect((1, 1, 1))
ax.set_xlabel('x / mm'); ax.set_ylabel('y / mm'); ax.set_zlabel('z / mm')
ax.view_init(elev=28, azim=-60)
ax.set_title('Koordinatensystem der Simulation\n(KiCad-Koordinaten, +y zeigt zur Steckzunge, +z aus der Bestückseite)', fontsize=10)

# ---------- 3D-Keulen
sel = [(np.argmin(abs(mp.f - 100e6)), 'DM'), (np.argmin(abs(mp.f - 100e6)), 'CM'), (np.argmin(abs(mp.f - 900e6)), 'DM'), (np.argmin(abs(mp.f - 900e6)), 'CM')]
pos = [2, 3, 5, 6]
TH, PH = np.meshgrid(th, ph, indexing='ij')
for (fi, mode), k in zip(sel, pos):
    ax = fig.add_subplot(2, 3, k, projection='3d')
    E = field_mode(mode, fi); En = E / E.max()
    rr = 55 * En
    X = rr * np.sin(TH) * np.cos(PH); Y = rr * np.sin(TH) * np.sin(PH); Z = rr * np.cos(TH)
    ax.plot_surface(X, Y, Z, facecolors=plt.cm.viridis(np.clip((20 * np.log10(En + 1e-9) + 15) / 15, 0, 1)), rstride=1, cstride=1, lw=0, antialiased=True, alpha=.55, shade=False)
    board(ax, alpha=1)
    ax.set_xlim(-60, 60); ax.set_ylim(-60, 60); ax.set_zlim(-60, 60); ax.set_box_aspect((1, 1, 1))
    ax.set_xticks([]); ax.set_yticks([]); ax.set_zticks([])
    for v, lab, col in (((1, 0, 0), 'x', 'r'), ((0, 1, 0), 'y', 'g'), ((0, 0, 1), 'z', 'b')):
        ax.quiver(0, 0, 0, *(np.array(v) * 62), color=col, lw=1.2, arrow_length_ratio=.1); ax.text(*(np.array(v) * 68), lab, color=col)
    ax.view_init(elev=28, azim=-60)
    Emax = 20 * np.log10(E.max() / 10) + 120
    ax.set_title(f'{mode} am S3, {mp.f[fi]/1e6:.0f} MHz\nRadius |E| linear, Farbe −15…0 dB, Max {Emax:.0f} dBµV/m pro V in 10 m', fontsize=9)
plt.tight_layout(); plt.savefig(os.path.join(OUT, '03b_pattern_3d.png'), dpi=110)
