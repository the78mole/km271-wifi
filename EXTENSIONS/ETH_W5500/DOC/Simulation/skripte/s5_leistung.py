#!/usr/bin/env python3
"""S5: Stromaufnahme aus der Buderus-5-V-Schiene, WLAN gegen Ethernet.
Stationaere Bilanz: 3,3-V-Last -> TPS62162 (Wirkungsgrad aus Datenblatt Bild 12) -> D9 -> Ri -> 5 V.
Kein USB, kein PoE. Alle Lastwerte stehen oben und lassen sich anpassen."""
import os, math, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
V0, RI = 5.0, 1.0                      # wie DOC/Power-Analysis
# --- Lasten an +3V3 in mA ------------------------------------------------------
BASIS     = 60                         # CPU, Pegelwandler, LEDs, Funk aus (Annahme wie Power-Analysis; S3-Datenblatt 33..108)
CPU_MAX   = 108                        # S3, 240 MHz, beide Kerne unter Last, Funk aus
RX, IDLE, TX = 95, 33, 355             # S3-Datenblatt: Empfang, CPU wartend, Senden 802.11b
WLAN_PS_AUS = (RX-IDLE) + .02*(TX-RX)  # Empfaenger immer an, 2 % Sendeanteil (Annahme)
WLAN_PS_AN  = .10*(RX-IDLE) + .01*(TX-IDLE)  # 10 % Empfang, 1 % Senden (Annahme)
WLAN_SPITZE = 360                      # wie Power-Analysis: 420 mA insgesamt
LED       = 8                          # Link gelb 4 mA (330 R), D9/D10 je 2 mA (680 R)
ETH_100   = 130 + LED                  # W5500-Datenblatt 5.4: Link 128, Senden 132
ETH_10    = 77 + 6                     # 75 / 79 mA
ETH_OFFEN = 65                         # kein Kabel, Auto-Negotiation
ETH_PD    = 13                         # Power Down
# --- Wandler --------------------------------------------------------------------
_I = [.01,.05,.1,.2,.3,.4,.5,.6,.8,1.]; _E = [.86,.89,.91,.925,.925,.915,.90,.89,.875,.86]
eta = lambda i: float(np.interp(i, _I, _E))
vf  = lambda i: 1.74*.02585*math.log(i/2e-4+1) + .2*i          # D9 1N5819WS
def quelle(i3, ri=RI, v0=V0):
    """liefert Strom aus der 5-V-Schiene, Spannung am Steckplatz, Spannung am Wandler"""
    p = 3.3*i3/eta(i3); i = p/4.5
    for _ in range(200):
        i = .5*i + .5*p/max(v0-ri*i-vf(i), 1.)
    return i, v0-ri*i, v0-ri*i-vf(i)
def ri_grenze(i3, v0=V0):
    """groesster Innenwiderstand, bei dem +3V3 noch geregelt wird (100-%-Betrieb: Ie = Ia)"""
    return (v0 - vf(i3) - 3.3 - i3*(.42+.029))/i3
FAELLE = [  # Name, WLAN-Mittel, ETH-Mittel, WLAN aktiv
 ('Nur WLAN, Energiesparen an',        WLAN_PS_AN,  0,         1),
 ('Nur WLAN, Energiesparen aus',       WLAN_PS_AUS, 0,         1),
 ('Nur Ethernet 100 Mbit/s',           0,           ETH_100,   0),
 ('Nur Ethernet 10 Mbit/s',            0,           ETH_10,    0),
 ('Beides aktiv, Energiesparen an',    WLAN_PS_AN,  ETH_100,   1),
 ('Beides aktiv, Energiesparen aus',   WLAN_PS_AUS, ETH_100,   1),
 ('WLAN aktiv, Ethernet ohne Kabel',   WLAN_PS_AUS, ETH_OFFEN, 1),
 ('WLAN aktiv, W5500 in Power Down',   WLAN_PS_AUS, ETH_PD,    1)]
def rechne():
    out = []
    for n, w, e, funk in FAELLE:
        m = (BASIS+w+e)/1e3; s = ((BASIS+WLAN_SPITZE) if funk else CPU_MAX)/1e3 + e/1e3
        im, vm, _ = quelle(m); is_, vs, _ = quelle(s)
        out.append(dict(name=n, i3=m, teile=(BASIS/1e3, w/1e3, e/1e3), im=im, pm=V0*im, s3=s, isp=is_, vs=vs, ri=ri_grenze(s)))
    return out
if __name__ == '__main__':
    R = rechne()
    print('| Betriebsart | Mittel +3,3 V | Mittel aus 5 V | Leistung | Spitze +3,3 V | Spitze aus 5 V | Steckplatz bei Spitze | Ri-Grenze |\n|---|---|---|---|---|---|---|---|')
    k = lambda x, d: f'{x:.{d}f}'.replace('.', ',')
    for r in R:
        print(f"| {r['name']} | {r['i3']*1e3:.0f} mA | {r['im']*1e3:.0f} mA | {k(r['pm'],2)} W | {r['s3']*1e3:.0f} mA | {r['isp']*1e3:.0f} mA | {k(r['vs'],2)} V | {k(r['ri'],1)} Ω |")
    C = ['#8a8984', '#257de0', '#f47230']; INK, MUT = '#0b0b0b', '#52514e'
    fig, ax = plt.subplots(1, 2, figsize=(13.5, 5.2), sharey=True, layout='constrained', facecolor='#fcfcfb')
    y = np.arange(len(R))[::-1]
    for a in ax:
        a.set_facecolor('#fcfcfb'); a.grid(axis='x', color='#e4e3df', lw=.8); a.set_axisbelow(True)
        for s in ('top', 'right', 'left'): a.spines[s].set_visible(False)
        a.spines['bottom'].set_color('#c3c2b7'); a.tick_params(length=0, colors=MUT)
    left = np.zeros(len(R))
    for j, lab in enumerate(('Prozessor und Rest', 'WLAN', 'Ethernet (W5500 und LEDs)')):
        v = np.array([r['im']*1e3*r['teile'][j]/r['i3'] for r in R])
        ax[0].barh(y, v, .58, left=left, color=C[j], label=lab, edgecolor='#fcfcfb', lw=1.5); left += v
    for yy, r in zip(y, R): ax[0].text(r['im']*1e3+4, yy, f"{r['im']*1e3:.0f} mA, {k(r['pm'],2)} W", va='center', color=INK, fontsize=10)
    ax[0].set_yticks(y, [r['name'] for r in R], fontsize=10.5, color=INK); ax[0].set_xlim(0, 330)
    ax[0].set_title('Mittelwert', loc='left', color=INK, fontsize=12); ax[0].set_xlabel('Strom aus der Buderus-5-V-Schiene [mA]', color=MUT)
    ax[0].legend(frameon=False, fontsize=9.5, loc='upper center', bbox_to_anchor=(.42, -.13), ncols=3)
    ax[1].barh(y, [r['isp']*1e3 for r in R], .58, color='#52514e')
    for yy, r in zip(y, R): ax[1].text(r['isp']*1e3-6, yy, f"{r['isp']*1e3:.0f} mA", va='center', ha='right', color='white', fontsize=10)
    ax[1].axvline(400, color='#ec4647', lw=1.2, ls='--', zorder=0); ax[1].text(404, len(R)-.45, 'Ziel ohne Extension: 400 mA', color=MUT, fontsize=9)
    ax[1].set_xlim(0, 620); ax[1].set_ylim(-.6, len(R)-.1); ax[1].set_title('Spitze (WLAN sendet bzw. Prozessor voll ausgelastet)', loc='left', color=INK, fontsize=12); ax[1].set_xlabel('Strom aus der Buderus-5-V-Schiene [mA]', color=MUT)
    fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '9_leistung_wlan_eth.png'), dpi=120)
    print('Kontrolle 460 mA: %.0f mA, Grenze %.2f Ohm (Power-Analysis: 386 mA, 2,25 Ohm)' % (quelle(.46)[0]*1e3, ri_grenze(.46)))
