"""Auswertung USB mit Kabel (model_cable.py): Schirmanbindung R60 im Vergleich, Szenarien gegen CISPR 32 B.
analyze_cable.py <cable-rundir (p1..p3)> <nocable-rundir (e4.5_t0.02_p1..4)> <outdir>"""
import sys, os, json, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post import MultiPort

CAB, NOC, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.size': 10, 'axes.grid': True, 'grid.alpha': .3})
FMAX = 920e6     # darüber endet das Anregungsspektrum, die Energiebilanz geht dort nicht auf
mc = MultiPort([f'{CAB}/p{p}' for p in (1, 2, 3)], FMAX)            # Ports: U1 D+, U1 D-, R60
mn = MultiPort([f'{NOC}/e4.5_t0.02_p{p}' for p in (1, 2, 3, 4)], FMAX)  # Ports: J2 D+, J2 D-, U1 D+, U1 D-
CTVS, CPIN = 3e-12, 4e-12

R60 = {'R60 = 22 Ω (Bestückung heute)': lambda f: 22.0,
       'R60 = 22 Ω ∥ 10 nF': lambda f: 22.0 / (1 + 1j * 2 * np.pi * f * 22.0 * 10e-9),
       'R60 = 0 Ω (Schirm direkt auf GND)': lambda f: 1e-3}
RSTY = [dict(color='C3', marker='o', ms=5), dict(color='C2', marker='D', ms=6, mfc='none'), dict(color='C0', marker='x', ms=5)]
RCOL = [q['color'] for q in RSTY]

FS_BIT = 12e6; T = 2 / FS_BIT
nn = np.arange(1, int(1e9 * T) + 1); fn = nn / T
odd = nn % 2 == 1        # gerade Harmonische sind beim 50-%-Rechteck praktisch null
def wave(tr, tf, skew=0.0, inv=False, dt=0.01e-9):
    t = np.arange(0, T, dt); half = T / 2; r = 1.25 * tr; fl = 1.25 * tf
    v = np.interp((t - skew) % T, [0, r, half, half + fl, T], [0, 3.3, 3.3, 0, 0])
    if inv: v = 3.3 - v
    return (np.fft.rfft(v) / len(t) * 2)[nn]
SCEN = {'A: S3 sendet, Treiber 45 Ω': dict(Zs=45 + 2.2, tr=(4e-9, 4e-9, 4e-9, 4e-9)),
        'B: S3 sendet, harter Treiber 10 Ω': dict(Zs=10 + 2.2, tr=(4e-9, 4e-9, 4e-9, 4e-9)),
        'E: wie A, Flanken-Fehlpaarung 10 % + 0,3 ns Versatz': dict(Zs=45 + 2.2, tr=(4e-9, 4e-9, 4.4e-9, 4.4e-9), skew=0.3e-9),
        'E*: wie E, nur der Gleichtaktanteil der Quelle (ideal symmetrisches Kabel)': dict(Zs=45 + 2.2, tr=(4e-9, 4e-9, 4.4e-9, 4.4e-9), skew=0.3e-9, cm=True)}
def volts(sc):
    trp, tfp, trm, tfm = sc['tr']
    p, m = wave(trp, tfp), wave(tfm, trm, sc.get('skew', 0.0), inv=True)
    return ((p + m) / 2, (p + m) / 2) if sc.get('cm') else (p, m)

def E10(Et, Ep): return np.sqrt(np.abs(Et) ** 2 + np.abs(Ep) ** 2).max() / 10 / np.sqrt(2)   # Effektivwert in 10 m

def field_cable(Zs_src, z60, Vp, Vm):
    """Max-E in 10 m je Harmonische (dBµV/m) für Kabelmodell, Quellen an U1 D+/D-."""
    out = np.full(len(fn), np.nan)
    for fi, f in enumerate(mc.f):
        n = int(round(f * T)) - 1
        Zc = 1 / (1j * 2 * np.pi * f * CPIN); Zs = np.array([Zs_src, Zs_src, z60(f)], complex)
        Zeq = Zs.copy(); Zeq[:2] = Zs[:2] * Zc / (Zs[:2] + Zc)
        Vs = np.array([Vp[n] * Zc / (Zs[0] + Zc), Vm[n] * Zc / (Zs[1] + Zc), 0], complex)
        a, b, V, I = mc.solve(fi, Vs, Zeq)
        out[n] = 20 * np.log10(E10(*mc.field(fi, a)) + 1e-30) + 120
    return out
def field_nocable(Zs_src, Vp, Vm):
    """Wie oben, Platine ohne Kabel (J2 mit 45 Ω je Leitung abgeschlossen), auf die Harmonischen interpoliert."""
    lf = np.log(mn.f); res = []
    Tt = np.zeros((len(mn.f), 2) + mn.Et.shape[1:3], complex); Tp = np.zeros_like(Tt)
    C = np.array([CTVS, CTVS, CPIN, CPIN]); Zs = np.array([45, 45, Zs_src, Zs_src], complex)
    for fi, f in enumerate(mn.f):
        Zc = 1 / (1j * 2 * np.pi * f * C); Zeq = Zs * Zc / (Zs + Zc)
        for k, p in enumerate((2, 3)):
            Vs = np.zeros(4, complex); Vs[p] = Zc[p] / (Zs[p] + Zc[p])
            a, b, V, I = mn.solve(fi, Vs, Zeq); Tt[fi, k], Tp[fi, k] = mn.field(fi, a)
    m = (fn >= mn.f[0]) & (fn <= mn.f[-1]); out = np.full(len(fn), np.nan)
    def ip(A):
        Af = A.reshape(len(mn.f), -1)
        re = np.array([np.interp(np.log(fn[m]), lf, Af[:, j].real) for j in range(Af.shape[1])]).T
        im = np.array([np.interp(np.log(fn[m]), lf, Af[:, j].imag) for j in range(Af.shape[1])]).T
        return (re + 1j * im).reshape((m.sum(),) + A.shape[1:])
    It, Ip = ip(Tt), ip(Tp)
    Et = It[:, 0] * Vp[m, None, None] + It[:, 1] * Vm[m, None, None]
    Ep = Ip[:, 0] * Vp[m, None, None] + Ip[:, 1] * Vm[m, None, None]
    out[m] = 20 * np.log10(np.sqrt(np.abs(Et) ** 2 + np.abs(Ep) ** 2).max(axis=(1, 2)) / 10 / np.sqrt(2) + 1e-30) + 120
    return out
def cispr(f): return np.where(f < 230e6, 30.0, 37.0)

summary = {}
fig, axs = plt.subplots(len(SCEN), 1, figsize=(11, 4.2 * len(SCEN)), sharex=True)
for ax, (name, sc) in zip(axs, SCEN.items()):
    Vp, Vm = volts(sc); summary[name] = {}
    E0 = field_nocable(sc['Zs'], Vp, Vm)
    ax.semilogx(fn[odd] / 1e6, E0[odd], 's', ms=3, color='0.6', label='ohne Kabel (Platine allein)')
    for (rn, z60), q in zip(R60.items(), RSTY):
        E = field_cable(sc['Zs'], z60, Vp, Vm)
        ax.semilogx(fn[odd] / 1e6, E[odd], ls='', **q, label=f'1 m Kabel, {rn}')
        ok = ~np.isnan(E); marg = cispr(fn[ok]) - E[ok]
        summary[name][rn] = dict(max_dBuV_m=float(np.nanmax(E)), f_max_MHz=float(fn[ok][np.nanargmax(E[ok])] / 1e6),
                                 min_abstand_dB=float(marg.min()), f_min_abstand_MHz=float(fn[ok][np.argmin(marg)] / 1e6))
    ok = ~np.isnan(E0); marg = cispr(fn[ok]) - E0[ok]
    summary[name]['ohne Kabel'] = dict(max_dBuV_m=float(np.nanmax(E0)), f_max_MHz=float(fn[ok][np.nanargmax(E0[ok])] / 1e6),
                                       min_abstand_dB=float(marg.min()), f_min_abstand_MHz=float(fn[ok][np.argmin(marg)] / 1e6))
    ax.plot([30, 230, 230, 1000], [30, 30, 37, 37], 'k-', lw=2, label='CISPR 32 Klasse B, 10 m (QP)')
    ax.set_ylim(-45, 45); ax.set_title(name, fontsize=10); ax.set_ylabel('E in 10 m / dBµV/m')
    ax.legend(fontsize=7, loc='lower left', ncol=2)
axs[-1].set_xlim(30, 1000); axs[-1].set_xlabel('f / MHz')
fig.suptitle('USB-FS-Dauerwechsel (6-MHz-Rechteck) mit 1 m USB-Kabel, Host-Ende 45 Ω je Leitung, Schirm am Host auf Masse\n'
             'Spektrallinien, Freiraum, Maximum über alle Richtungen', fontsize=10)
fig.tight_layout(rect=(0, 0, 1, .985)); fig.savefig(f'{OUT}/09_kabel_szenarien.png', dpi=110); plt.close(fig)

# Transfer je Volt Gleich-/Gegentakt an U1 (ohne Flankenspektrum)
cur = {}
fig, ax = plt.subplots(1, 2, figsize=(13, 4.5), sharey=True)
for col, (mode, sgn) in enumerate((('Gegentakt (DM)', -1), ('Gleichtakt (CM)', 1))):
    for (rn, z60), c in zip(R60.items(), RCOL):
        y = []
        for fi, f in enumerate(mc.f):
            Zc = 1 / (1j * 2 * np.pi * f * CPIN); Zs = np.array([47.2, 47.2, z60(f)], complex)
            Zeq = Zs.copy(); Zeq[:2] = Zs[:2] * Zc / (Zs[:2] + Zc)
            Vs = np.array([0.5, 0.5 * sgn, 0]) * np.r_[Zc / (Zs[:2] + Zc), 0]
            a, b, V, I = mc.solve(fi, Vs, Zeq); y.append(20 * np.log10(E10(*mc.field(fi, a)) * np.sqrt(2) * 10) + 120)
        cur[mode, rn] = np.array(y); ax[col].semilogx(mc.f / 1e6, y, color=c, ls='--' if '10 nF' in rn else '-', zorder=4 if '10 nF' in rn else 3, label=f'1 m Kabel, {rn}')
    y0 = []
    C = np.array([CTVS, CTVS, CPIN, CPIN]); Zs = np.array([45, 45, 47.2, 47.2], complex)
    for fi, f in enumerate(mn.f):
        Zc = 1 / (1j * 2 * np.pi * f * C); Zeq = Zs * Zc / (Zs + Zc)
        Vs = np.array([0, 0, 0.5, 0.5 * sgn]) * Zc / (Zs + Zc)
        a, b, V, I = mn.solve(fi, Vs, Zeq); y0.append(20 * np.log10(E10(*mn.field(fi, a)) * np.sqrt(2) * 10) + 120)
    ax[col].semilogx(mn.f / 1e6, y0, color='0.5', ls='--', label='ohne Kabel')
    ax[col].set_title(f'{mode}: 1 V Leerlaufspannung an U1 (je Leitung ±0,5 V bzw. 0,5 V)', fontsize=9)
    ax[col].set_xlabel('f / MHz'); ax[col].set_xlim(30, 1000)
ax[0].set_ylabel('max. |E| in 1 m / dBµV/m je V'); ax[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig(f'{OUT}/10_kabel_transfer.png', dpi=110); plt.close(fig)

# Änderung gegenüber der heutigen Bestückung, je Frequenzband: Mittel, bestenfalls, schlimmstenfalls (dB)
r0, *rest = R60
for mode in ('Gegentakt (DM)', 'Gleichtakt (CM)'):
    for rn in rest:
        d = cur[mode, rn] - cur[mode, r0]
        summary.setdefault('Aenderung gegen 22 Ohm / dB', {})[f'{mode}, {rn}'] = {
            f'{lo}-{hi} MHz': [round(float(v), 1) for v in (d[m].mean(), d[m].min(), d[m].max())]
            for lo, hi in ((30, 100), (100, 230), (230, 920)) for m in [(mc.f >= lo * 1e6) & (mc.f < hi * 1e6)]}
json.dump(summary, open(f'{OUT}/kennwerte_kabel.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps(summary, indent=1, ensure_ascii=False))
