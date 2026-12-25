"""Auswertung antenna.py: S11, Richtdiagramme, 3D-Keule.
plot_antenna.py <board-run> <free-run> <outdir> [weitere Platinen-Läufe (FR4-Varianten) ...]"""
import sys, os, pickle, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
B, F, OUT = sys.argv[1:4]
VAR = [pickle.load(open(f'{d}/result.pkl', 'rb')) for d in sys.argv[4:]]
vlab = lambda r: f'εr {r["eps"]:.1f} / tanδ {r["tand"]:.2f}'.replace('.', ',')
rb = pickle.load(open(f'{B}/result.pkl', 'rb')); gb = pickle.load(open(f'{B}/geom.pkl', 'rb'))
rf = pickle.load(open(f'{F}/result.pkl', 'rb')) if os.path.exists(f'{F}/result.pkl') else None
Z0 = 376.73; KI = 1  # Index 2,442 GHz

def prad(r, k):
    """Abgestrahlte Leistung, integriert über die Fernfeldkugel (r = 1 m). Muss zu Prad aus CalcNF2FF passen,
    verlustfrei auch zur angenommenen Leistung (siehe Läufe ant_ll_*)."""
    t = np.radians(r['theta']); dt = np.radians(r['theta'][1] - r['theta'][0]); dp = np.radians(r['phi'][1] - r['phi'][0])
    U = (np.abs(r['E_theta'][k]) ** 2 + np.abs(r['E_phi'][k]) ** 2) / (2 * Z0)
    return float(np.sum(U * np.sin(t)[:, None]) * dt * dp)
def gain(r, k):
    """Richtfaktor D [dBi] und realisierter Gewinn bezogen auf akzeptierte Leistung (= D * eta_rad)."""
    E2 = np.abs(r['E_theta'][k]) ** 2 + np.abs(r['E_phi'][k]) ** 2
    U = E2 / (2 * Z0)                       # r = 1 m
    P = prad(r, k); D = 4 * np.pi * U / P
    eta = P / r['Pacc'][k]
    return D, eta, np.abs(r['E_theta'][k]) ** 2 / (2 * Z0) * 4 * np.pi / P, np.abs(r['E_phi'][k]) ** 2 / (2 * Z0) * 4 * np.pi / P
db = lambda v: 10 * np.log10(np.maximum(v, 1e-6))
kw = {}
for name, r in (('Platine', rb), ('Modul allein', rf)):
    if r is None: continue
    i = np.argmin(np.abs(r['s11']))
    D, eta, _, _ = gain(r, KI)
    kw[name] = dict(f_res_GHz=r['f'][i] / 1e9, s11_min_dB=20 * np.log10(np.abs(r['s11'][i])),
                    s11_2442_dB=float(20 * np.log10(np.abs(np.interp(2.442e9, r['f'], np.abs(r['s11']))))),
                    Dmax_dBi=float(db(D.max())), eta_rad=[prad(r, k) / float(r['Pacc'][k]) for k in range(3)],
                    Gmax_dBi=float(db((D * eta).max())))
    t, p = np.unravel_index(np.argmax(D), D.shape); kw[name]['max_theta_phi'] = (float(r['theta'][t]), float(r['phi'][p]))
for r in VAR:
    D, eta, _, _ = gain(r, KI); i = np.argmin(np.abs(r['s11']))
    kw['Platine ' + vlab(r)] = dict(f_res_GHz=r['f'][i] / 1e9, s11_min_dB=20 * np.log10(np.abs(r['s11'][i])), Dmax_dBi=float(db(D.max())),
                                     eta_rad=[prad(r, k) / float(r['Pacc'][k]) for k in range(3)], Gmax_dBi=float(db((D * eta).max())))
import json; json.dump(kw, open(f'{OUT}/antenne_kennwerte.json', 'w'), indent=1, ensure_ascii=False); print(json.dumps(kw, indent=1, ensure_ascii=False))

# ---- S11
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for name, r, c in (('auf KM271-Platine', rb, 'C0'), ('Modul allein (Freiraum)', rf, 'C1')):
    if r is None: continue
    ax[0].plot(r['f'] / 1e9, 20 * np.log10(np.abs(r['s11'])), c, label=name)
    ax[1].plot(r['f'] / 1e9, r['zin'].real, c, label=f'Re Z, {name}'); ax[1].plot(r['f'] / 1e9, r['zin'].imag, c + '--', label=f'Im Z, {name}')
for n, r in enumerate(VAR):
    ax[0].plot(r['f'] / 1e9, 20 * np.log10(np.abs(r['s11'])), color=f'C{n + 2}', lw=.9, label=f'Platine, {vlab(r)}')
ax[0].lines[0].set_label('auf KM271-Platine, εr 4,5 / tanδ 0,02 (nominal)')
for a in ax:
    a.axvspan(2.400, 2.4835, color='0.85', zorder=0); a.grid(alpha=.3); a.set_xlabel('f / GHz'); a.legend(fontsize=8)
ax[0].set_ylabel('|S11| / dB (50 Ω, ohne Anpassnetz)'); ax[1].set_ylabel('Zin / Ω'); ax[1].set_ylim(-150, 250)
ax[0].set_title('Eingangsreflexion am Antennenfußpunkt'); ax[1].set_title('Fußpunktimpedanz')
fig.tight_layout(); fig.savefig(f'{OUT}/07_antenne_s11.png', dpi=130); plt.close(fig)

# ---- Schnitte (Richtfaktor, dBi)
th, ph = rb['theta'], rb['phi']
def cut(r, plane):
    D, _, Dt, Dp = gain(r, KI)
    t, p = r['theta'], r['phi']
    if plane == 'xy':      # theta = 90, über phi
        i = np.argmin(abs(t - 90)); return np.radians(p), D[i], Dt[i], Dp[i]
    j0, j1 = np.argmin(abs(p - (0 if plane == 'xz' else 90))), np.argmin(abs(p - (180 if plane == 'xz' else 270)))
    ang = np.r_[t, 360 - t[::-1]]
    return np.radians(ang), np.r_[D[:, j0], D[::-1, j1]], np.r_[Dt[:, j0], Dt[::-1, j1]], np.r_[Dp[:, j0], Dp[::-1, j1]]
fig = plt.figure(figsize=(15, 5.4))
titles = {'xy': 'Platinenebene, Draufsicht wie KiCad (Winkel φ)', 'xz': 'Längsschnitt x–z (Winkel θ ab Bestückseite)', 'yz': 'Querschnitt y–z (Winkel θ ab Bestückseite)'}
labels = {'xy': [(0, 'rechts\n(Modulseite)'), (90, 'Unterkante\n(Steckzunge)'), (180, 'links\n(USB-Seite)'), (270, 'Oberkante\n(Antenne)')],
          'xz': [(0, 'Bestückseite'), (90, 'rechts'), (180, 'Lötseite'), (270, 'links')],
          'yz': [(0, 'Bestückseite'), (90, 'Unterkante\n(Steckzunge)'), (180, 'Lötseite'), (270, 'Oberkante\n(Antenne)')]}
for n, pl in enumerate(('xy', 'xz', 'yz')):
    a = fig.add_subplot(1, 3, n + 1, projection='polar')
    for name, r, c in (('auf KM271-Platine', rb, 'C0'), ('Modul allein (Vergleich)', rf, 'C1')):
        if r is None: continue
        ang, D, Dt, Dp = cut(r, pl)
        a.plot(ang, np.clip(db(D), -20, None), c, lw=2, label=f'{name} gesamt')
        if r is rb:
            for m, rv in enumerate(VAR):
                av, Dv, _, _ = cut(rv, pl)
                a.plot(av, np.clip(db(Dv), -20, None), color=f'C{m + 2}', lw=.9, label=f'Platine, {vlab(rv)}')
            a.plot(ang, np.clip(db(Dt), -20, None), c, lw=.8, ls='--', label='Platine, Anteil Eθ')
            a.plot(ang, np.clip(db(Dp), -20, None), c, lw=.8, ls=':', label='Platine, Anteil Eφ')
    a.set_rlim(-20, 6); a.set_rticks([-20, -15, -10, -5, 0, 5]); a.set_title(titles[pl], fontsize=10, pad=14)
    if pl != 'xy': a.set_theta_zero_location('N')
    a.set_theta_direction(-1)
    a.set_xticks(np.radians([l[0] for l in labels[pl]])); a.set_xticklabels([l[1] for l in labels[pl]], fontsize=8)
    if n == 0: a.legend(fontsize=7, loc='lower left', bbox_to_anchor=(-.25, -.18))
fig.suptitle('ESP32-S3-WROOM-1-Antenne, Richtfaktor in dBi bei 2,442 GHz (Modul ohne Anpassnetz, 50-Ω-Fußpunkt)', fontsize=11)
fig.tight_layout(); fig.savefig(f'{OUT}/08_antenne_schnitte.png', dpi=130); plt.close(fig)

# ---- 3D-Keule + Platine
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fig = plt.figure(figsize=(13, 6))
for n, (name, r) in enumerate((('auf KM271-Platine', rb), ('Modul allein', rf))):
    if r is None: continue
    D, _, _, _ = gain(r, KI); Ddb = db(D)
    t = np.radians(r['theta'])[:, None]; p = np.radians(np.r_[r['phi'], 360])[None, :]
    Dw = np.c_[Ddb, Ddb[:, :1]]
    R = np.clip(Dw + 20, 0, None) / 26 * 95                       # Radius: dBi -20..+6 -> 0..60 mm
    X, Y, Zs = R * np.sin(t) * np.cos(p), R * np.sin(t) * np.sin(p), R * np.cos(t)
    a = fig.add_subplot(1, 2, n + 1, projection='3d')
    col = plt.cm.viridis(np.clip((Dw + 15) / 20, 0, 1))
    ac = gb['ant'].centroid                                       # Keule an die Antenne setzen (Fernfeld: nur Richtung)
    ox, oy = ac.x - r['center'][0], -(ac.y - r['center'][1])
    a.plot_surface(X + ox, -Y + oy, Zs + 2.4, facecolors=col, rstride=1, cstride=1, linewidth=0, alpha=.4, shade=False)
    cx, cy = r['center'][0], r['center'][1]
    bp = np.array(gb['board'].exterior.coords) if not r['free'] else np.array([[147.58, 84.13], [165.58, 84.13], [165.58, 109.63], [147.58, 109.63], [147.58, 84.13]])
    a.add_collection3d(Poly3DCollection([list(zip(bp[:, 0] - cx, -(bp[:, 1] - cy), np.zeros(len(bp))))], fc='green', alpha=.5, ec='k'))
    an = gb['ant']
    for q in getattr(an, 'geoms', [an]):
        c = np.array(q.exterior.coords); a.plot(c[:, 0] - cx, -(c[:, 1] - cy), 2.4, 'orange', lw=1)
    m = np.array([[147.58, 84.13], [165.58, 84.13], [165.58, 109.63], [147.58, 109.63], [147.58, 84.13]])
    a.plot(m[:, 0] - cx, -(m[:, 1] - cy), 2.4, 'k', lw=.8)
    L = 105; a.set_xlim(ox / 2 - L, ox / 2 + L); a.set_ylim(oy / 2 - L, oy / 2 + L); a.set_zlim(-L, L); a.set_box_aspect((1, 1, 1))
    a.set_xlabel('x'); a.set_ylabel('y (Bild nach oben = KiCad −y)'); a.set_zlabel('z (Bestückseite)')
    a.view_init(28, -60)
    a.set_title(f'{name}: max. Richtfaktor {Ddb.max():.1f} dBi\nRadius ∝ dBi (−20…+6), Farbe −15…+5 dBi', fontsize=10)
fig.suptitle('Keule an der Antenne angesetzt: das Fernfeld hängt nur von der Richtung ab, nicht vom Bezugspunkt', fontsize=10, y=.97)
sm = plt.cm.ScalarMappable(cmap='viridis', norm=plt.Normalize(-15, 5)); fig.colorbar(sm, ax=fig.axes, shrink=.6, label='Richtfaktor / dBi')
fig.savefig(f'{OUT}/08b_antenne_3d.png', dpi=130); plt.close(fig)
