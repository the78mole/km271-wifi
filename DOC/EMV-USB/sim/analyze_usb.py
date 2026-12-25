"""Auswertung KM271 USB: Mixed-Mode-S-Parameter, Abstrahlung DM/CM, Szenarien mit USB-FS-Spektrum vs. CISPR 32.
analyze_usb.py <rundir> <outdir>"""
import sys, os, glob, json, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post import MultiPort

RUN, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.size': 10, 'axes.grid': True, 'grid.alpha': .3})

MATS = [('4.5', '0.02', 'εr 4,5 / tanδ 0,02 (nominal)'), ('4.2', '0.02', 'εr 4,2 / tanδ 0,02'), ('4.8', '0.02', 'εr 4,8 / tanδ 0,02'),
        ('4.5', '0.01', 'εr 4,5 / tanδ 0,01'), ('4.5', '0.03', 'εr 4,5 / tanδ 0,03')]
FMAX = 920e6     # darüber endet das Anregungsspektrum, die Energiebilanz geht dort nicht auf
MP = {}
for e, t, lab in MATS:
    dirs = [f'{RUN}/e{e}_t{t}_p{p}' for p in (1, 2, 3, 4)]
    if all(os.path.exists(d + '/result.pkl') for d in dirs): MP[(e, t)] = (MultiPort(dirs, FMAX), lab)
print('Materialvarianten vollständig:', list(MP))
nom = MP[('4.5', '0.02')][0]
f = nom.f; fM = f / 1e6
th = np.radians(nom.theta); ph = np.radians(nom.phi)
W = np.sin(th)[:, None] * np.ones(len(ph))[None, :]          # Raumwinkelgewicht

# ---------------- Mixed-Mode
M = np.array([[1, -1, 0, 0], [0, 0, 1, -1], [1, 1, 0, 0], [0, 0, 1, 1]]) / np.sqrt(2)   # (d_J2, d_U1, c_J2, c_U1)
def mixed(S): return M @ S @ M.T
def db(x): return 20 * np.log10(np.abs(x) + 1e-30)

fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
for (e, t), (mp, lab) in MP.items():
    Sm = np.array([mixed(S) for S in mp.S])
    ls = '-' if (e, t) == ('4.5', '0.02') else '--'
    ax[0].semilogx(fM, db(Sm[:, 0, 0]), ls, label=f'Sdd11 J2 · {lab}')
    ax[0].semilogx(fM, db(Sm[:, 1, 0]), ls, alpha=.6)
    ax[1].semilogx(fM, db(Sm[:, 3, 0]), ls, label=lab)
ax[0].set_title('Differenziell (Bezug 100 Ω): Sdd11 an J2 (oben), Sdd21 J2→S3 (blass)'); ax[0].set_xlabel('f / MHz'); ax[0].set_ylabel('dB')
ax[1].set_title('Modenwandlung Scd21: DM an J2 → CM am S3'); ax[1].set_xlabel('f / MHz'); ax[1].set_ylabel('dB')
ax[0].legend(fontsize=7); ax[1].legend(fontsize=7)
plt.tight_layout(); plt.savefig(f'{OUT}/01_sparam_mixed.png', dpi=110); plt.close()

# ---------------- Feld je Mode (alle Ports 50 Ohm angepasst), Einspeisung am S3
def emax(Et, Ep): return np.sqrt(np.abs(Et) ** 2 + np.abs(Ep) ** 2).max(axis=(-2, -1))
def field_mode(mp, mode, side='U1', Z=50.0, C=None):
    """1 V Leerlauf DM (±0,5 V) bzw. CM (je 1 V) an einem Portpaar, alle Ports Z, Ergebnis E @ 1 m [f,th,ph]."""
    pp = (2, 3) if side == 'U1' else (0, 1)
    sgn = (1, -1) if mode == 'DM' else (1, 1)
    amp = 0.5 if mode == 'DM' else 1.0
    Et = np.zeros(mp.Et.shape[:3], complex); Ep = np.zeros_like(Et)
    for fi, ff in enumerate(mp.f):
        Vs = np.zeros(4, complex); Vs[pp[0]] = amp * sgn[0]; Vs[pp[1]] = amp * sgn[1]
        a, b, V, I = mp.solve(fi, Vs, np.full(4, Z))
        Et[fi], Ep[fi] = mp.field(fi, a)
    return Et, Ep

fig, ax = plt.subplots(figsize=(8, 5))
for (e, t), (mp, lab) in MP.items():
    ls = '-' if (e, t) == ('4.5', '0.02') else '--'
    for mode, c in (('DM', 'C0'), ('CM', 'C3')):
        Et, Ep = field_mode(mp, mode)
        ax.semilogx(fM, db(emax(Et, Ep) / 10) + 120, ls, color=c, alpha=1 if ls == '-' else .5,
                    label=f'{mode} · {lab}' if ls == '-' or mode == 'DM' else None)
ax.set_title('Max. Feldstärke in 10 m je 1 V Quellspannung am S3 (alle Enden 50 Ω)\nDM blau, CM rot; gestrichelt = FR4-Varianten')
ax.set_xlabel('f / MHz'); ax.set_ylabel('dBµV/m pro V'); ax.legend(fontsize=7)
plt.tight_layout(); plt.savefig(f'{OUT}/02_transfer_dm_cm.png', dpi=110); plt.close()

# ---------------- Abstrahlcharakteristik (nominal, DM am S3)
EtD, EpD = field_mode(nom, 'DM'); EtC, EpC = field_mode(nom, 'CM')
sel = [np.argmin(abs(f - x)) for x in (100e6, 300e6, 900e6)]
fig, ax = plt.subplots(2, 3, figsize=(14, 7.5))
for r, (Et, Ep, mn) in enumerate(((EtD, EpD, 'DM'), (EtC, EpC, 'CM'))):
    for c, fi in enumerate(sel):
        E = np.sqrt(np.abs(Et[fi]) ** 2 + np.abs(Ep[fi]) ** 2)
        Ed = db(E / E.max())
        im = ax[r, c].pcolormesh(nom.phi, nom.theta, np.clip(Ed, -15, 0), cmap='viridis', shading='auto', vmin=-15, vmax=0)
        ax[r, c].set_title(f'{mn} am S3, {f[fi]/1e6:.0f} MHz (0 dB = {db(E.max()/10)+120:.0f} dBµV/m/V @10 m)', fontsize=9)
        ax[r, c].set_xlabel('φ / ° (0° = +x, Platinenlängsachse)'); ax[r, c].set_ylabel('θ / ° (0° = über Bestückseite)')
        plt.colorbar(im, ax=ax[r, c], label='dB rel. Maximum', ticks=[-15, -12, -9, -6, -3, 0])
plt.tight_layout(); plt.savefig(f'{OUT}/03_pattern.png', dpi=110); plt.close()

# ---------------- USB-FS-Szenarien
FS_BIT = 12e6; T = 2 / FS_BIT              # KJKJ-Wechselmuster = 6-MHz-Rechteck (worst case, Spektrallinien)
def trap(n, tr, tf, V=3.3, dt=0.01e-9, shift=0.0):
    """D-Leitungs-Spannung über eine Periode (Leerlauf-Quelle), 0..V, 10-90% tr/tf -> Fourier-Koeffizient Harmonische n."""
    t = np.arange(0, T, dt); half = T / 2
    r = 1.25 * tr; fl = 1.25 * tf                    # 0-100%-Dauer aus 10-90 %
    v = np.interp((t - shift) % T, [0, r, half, half + fl, T], [0, V, V, 0, 0])
    c = np.fft.rfft(v) / len(t) * 2
    return c[n]
nmax = int(1e9 / (1 / T)); nn = np.arange(1, nmax + 1); fn = nn / T
def harmonics(tr_p, tf_p, tr_m, tf_m, skew=0.0):
    Vp = trap(nn, tr_p, tf_p)
    t = np.arange(0, T, 0.01e-9); half = T / 2
    # D- komplementär: fällt, wenn D+ steigt
    r = 1.25 * tf_m; fl = 1.25 * tr_m
    v = 3.3 - np.interp((t - skew) % T, [0, r, half, half + fl, T], [0, 3.3, 3.3, 0, 0])
    Vm = (np.fft.rfft(v) / len(t) * 2)[nn]
    return Vp, Vm
CTVS, CPIN = 3e-12, 4e-12
SCEN = {
    'A: S3 sendet, Treiber 45 Ω, Kabel 90 Ω diff.': dict(src='U1', Zs=45 + 2.2, Zl=45, tr=(4e-9, 4e-9, 4e-9, 4e-9)),
    'B: S3 sendet, harter Treiber 10 Ω': dict(src='U1', Zs=10 + 2.2, Zl=45, tr=(4e-9, 4e-9, 4e-9, 4e-9)),
    'C: wie A, Kabel fehlangepasst (300 Ω diff.)': dict(src='U1', Zs=45 + 2.2, Zl=150, tr=(4e-9, 4e-9, 4e-9, 4e-9)),
    'D: harter Treiber + Kabel fehlangepasst': dict(src='U1', Zs=10 + 2.2, Zl=150, tr=(4e-9, 4e-9, 4e-9, 4e-9)),
    'E: wie A, Flanken-Fehlpaarung 10 % + 0,3 ns Versatz': dict(src='U1', Zs=45 + 2.2, Zl=45, tr=(4e-9, 4e-9, 4.4e-9, 4.4e-9), skew=0.3e-9),
    'F: Host sendet über J2, S3 empfängt (hochohmig)': dict(src='J2', Zs=45, Zl=1e5, tr=(4e-9, 4e-9, 4e-9, 4e-9)),
}
def scen_field(mp, sc):
    """E @ 10 m (max über Kugel) je Harmonische, dBµV/m."""
    Vp, Vm = harmonics(*sc['tr'], skew=sc.get('skew', 0.0))
    srcp = (2, 3) if sc['src'] == 'U1' else (0, 1)
    Zs = np.full(4, sc['Zl'], complex); Zs[list(srcp)] = sc['Zs']
    C = np.array([CTVS, CTVS, CPIN, CPIN])
    # Transfer je Quellport (1 V), bei den ff-Stützstellen
    Tt = np.zeros((len(mp.f), 2) + mp.Et.shape[1:3], complex); Tp = np.zeros_like(Tt)
    for fi, ff in enumerate(mp.f):
        Yc = 1j * 2 * np.pi * ff * C; Zc = 1 / Yc
        Zeq = Zs * Zc / (Zs + Zc)
        for k, p in enumerate(srcp):
            Vs = np.zeros(4, complex); Vs[p] = Zc[p] / (Zs[p] + Zc[p])
            a, b, V, I = mp.solve(fi, Vs, Zeq)
            Tt[fi, k], Tp[fi, k] = mp.field(fi, a)
    # auf die Harmonischen interpolieren (Real/Imag, log f)
    lf = np.log(mp.f); out = np.zeros(len(fn))
    m = (fn >= mp.f[0]) & (fn <= mp.f[-1])
    def interp(A):
        Af = A.reshape(len(mp.f), -1)
        re = np.array([np.interp(np.log(fn[m]), lf, Af[:, j].real) for j in range(Af.shape[1])]).T
        im = np.array([np.interp(np.log(fn[m]), lf, Af[:, j].imag) for j in range(Af.shape[1])]).T
        return (re + 1j * im).reshape((m.sum(),) + A.shape[1:])
    Ti_t = interp(Tt); Ti_p = interp(Tp)
    Et = Ti_t[:, 0] * Vp[m, None, None] + Ti_t[:, 1] * Vm[m, None, None]
    Ep = Ti_p[:, 0] * Vp[m, None, None] + Ti_p[:, 1] * Vm[m, None, None]
    E10 = np.sqrt(np.abs(Et) ** 2 + np.abs(Ep) ** 2).max(axis=(1, 2)) / 10 / np.sqrt(2)   # Effektivwert
    out[m] = 20 * np.log10(E10 + 1e-30) + 120
    out[~m] = np.nan
    return out
def fr4dev(E, var):
    """Größte Abweichung der Varianten vom Nominalwert auf den relevanten Linien (max. 20 dB unter dem Maximum)."""
    if not var: return None
    rel = E > np.nanmax(E) - 20
    return {lab: float(np.nanmax(np.abs(v[rel] - E[rel]))) for lab, v in zip([l for k, (m, l) in MP.items() if k != ('4.5', '0.02')], var)}
def cispr(fx): return np.where(fx < 230e6, 30.0, 37.0)

summary = {}
fig, ax = plt.subplots(figsize=(11, 6))
for i, (name, sc) in enumerate(SCEN.items()):
    E = scen_field(nom, sc)
    Ep_ = np.where(E > -80, E, np.nan)
    ax.semilogx(fn / 1e6, Ep_, 'o', ms=3, color=f'C{i}', label=name)
    var = [scen_field(mp, sc) for k, (mp, lab) in MP.items() if k != ('4.5', '0.02')]
    if var:
        V = np.array(var); V = np.where(V > -80, V, np.nan)
        lo, hi = np.nanmin(np.r_[V, E[None]], 0), np.nanmax(np.r_[V, E[None]], 0)
        ax.vlines(fn / 1e6, lo, hi, color=f'C{i}', alpha=.5, lw=1.5)
    ok = ~np.isnan(E)
    marg = cispr(fn[ok]) - E[ok]
    summary[name] = dict(max_dBuV_m=float(np.nanmax(E)), f_max_MHz=float(fn[ok][np.argmax(E[ok])] / 1e6),
                         min_abstand_dB=float(marg.min()), f_min_abstand_MHz=float(fn[ok][np.argmin(marg)] / 1e6),
                         fr4_abw_dB=fr4dev(E, var), fr4_max_dB=[float(np.nanmax(v) - np.nanmax(E)) for v in var])
fx = np.array([30e6, 230e6, 230e6, 1e9])
ax.plot(fx / 1e6, [30, 30, 37, 37], 'k-', lw=2, label='CISPR 32 Klasse B, 10 m (QP)')
ax.set_xlim(30, 1000); ax.set_ylim(-60, 45)
ax.set_xlabel('f / MHz'); ax.set_ylabel('E in 10 m / dBµV/m (Freiraum, Maximum über alle Richtungen)')
ax.set_title('USB-FS-Dauerwechsel (6-MHz-Rechteck, 4 ns Flanken), nur Platine ohne Kabel\nPunkte = Spektrallinien bei FR4 nominal, senkrechte Striche = Streuung über FR4-Varianten')
ax.legend(fontsize=7, loc='lower left'); plt.tight_layout(); plt.savefig(f'{OUT}/04_szenarien_cispr.png', dpi=110); plt.close()

# Kennwerte
Sm = np.array([mixed(S) for S in nom.S])
k = {}
for x in (12e6, 48e6, 100e6, 480e6):
    i = np.argmin(abs(f - x)); k[f'{f[i]/1e6:.0f} MHz'] = dict(Sdd11=float(db(Sm[i, 0, 0])), Sdd21=float(db(Sm[i, 1, 0])), Scd21=float(db(Sm[i, 3, 0])))
json.dump(dict(szenarien=summary, sparam=k, laufzeiten={os.path.basename(d): None for d in []}), open(f'{OUT}/kennwerte.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps(summary, indent=1, ensure_ascii=False)); print(json.dumps(k, indent=1))
