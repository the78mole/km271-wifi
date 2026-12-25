"""Abhilfen gegen die Abstrahlung von SCLK, als Beschaltung der Ports gerechnet. abhilfe_eth.py <rundir> [<rundir mit GND-Kontakt>]
Kabel an: Abstand zu CISPR 32 Klasse B in dB (negativ: darüber) bei 8 und 26,7 MHz SPI-Takt, Flanke 3 ns, 10 m, Freiraum."""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../../../../DOC/EMV-USB/sim'))
from post import MultiPort
V, CIN, RT = 3.3, 5e-12, 40
def run(d, name):
    mp = MultiPort([f'{d}/{name}_p{i}' for i in (1, 2, 3)], 920e6)
    for j in (0, 1): mp.S[:, 2, j] = mp.S[:, j, 2]
    return mp
def rand(mp, R, C1=0, C2=0, tr=3e-9, R24=100):   # D12 parallel zu R24: 0,5 pF
    E = np.zeros(len(mp.f)); f = mp.f
    for i, ff in enumerate(f):
        w = 2 * np.pi * ff; zc = lambda C: 1.0 / (1j * w * C) + .1 + 1j * w * .8e-9     # Keramik 0603 mit 0,8 nH
        Z = RT + R; U = 1.0
        if C1: U = zc(C1) / (Z + zc(C1)); Z = Z * zc(C1) / (Z + zc(C1))
        ZL = 1 / (1j * w * CIN)
        if C2: ZL = ZL * zc(C2) / (ZL + zc(C2))
        a = mp.solve(i, [U, 0, 0], [Z, ZL, (1 / (1 / R24 + 1j * w * .5e-12) if R24 else 0) + .03 + 1j * w * 1.5e-9 + 1 / (1j * w * 1e-9)])[0]; t, p = mp.field(i, a)
        E[i] = np.sqrt(abs(t) ** 2 + abs(p) ** 2).max() / 10
    lim = np.where(f < 230e6, 30., 37.); x = np.pi * f * tr / .8; o = []
    for fc in (8e6, 26.67e6):
        L = 20 * np.log10(E * 2 * V / np.pi * fc / f * np.minimum(1, 1 / x) / 2 ** .5) + 120; m = np.argmin(lim - L); o += [round(float((lim - L)[m]), 1), int(f[m] / 1e6)]
    return o
F = {'R48 22 Ω (heute)': (22,), 'R48 47 Ω': (47,), 'R48 100 Ω': (100,), 'R48 22 Ω, 22 pF am Treiberende': (22, 22e-12), 'R48 47 Ω, 22 pF am Treiberende': (47, 22e-12), 'R48 47 Ω, 47 pF am Treiberende': (47, 47e-12),
     'R48 47 Ω, 22 pF an U3': (47, 0, 22e-12), 'Flanke 6 ns': (22, 0, 0, 6e-9), 'R48 100 Ω, Flanke 6 ns': (100, 0, 0, 6e-9), 'R48 22 Ω, R24 0 Ω': (22, 0, 0, 3e-9, 0), 'R48 100 Ω, R24 0 Ω': (100, 0, 0, 3e-9, 0)}
if __name__ == '__main__':
    for d in sys.argv[1:]:
        for n in ('eth_cab', 'eth'):
            if not os.path.exists(f'{d}/{n}_p3/result.pkl'): continue
            mp = run(d, n); print(d, 'mit Kabel' if 'cab' in n else 'ohne Kabel', '(Abstand 8 MHz, bei, Abstand 26,7 MHz, bei)')
            for k, v in F.items(): print('  %-34s' % k, *rand(mp, *v))
