"""openEMS-Modell der W5500-Extension auf dem KM271-WiFi: SCLK, Schirm (GNDPWR), C33 und ein Netzwerkkabel.
Nutzt Raster, Luftgitter und Superposition aus DOC/EMV-USB/sim, liest das Kupfer mit skripte/gnd/geo.py.

Kupfer: alle GND/GNDA-Flächen, -Leitungen, -Pads und -Vias, dazu SCLK und GNDPWR. Hauptboard als GND-Platte,
darauf das Schirmblech des ESP32-S3-Moduls, das dicht unter der Extension liegt.
Ports: 1 = SCLK am Hauptboard (Fuß von J1.9 gegen die Platte), 2 = SCLK an U3 gegen die Chipmasse, 3 = C33 (ab R24 in Reihe mit R24).
Ein Lauf = ein Port angeregt, die anderen mit 50 Ohm.

Mit --pair TX oder RX statt SCLK das Ethernet-Paar zwischen TR1 und Buchse: Port 1 = Gegentaktquelle (100 Ohm) an TR1,
Port 2 = 100 Ohm an J2, C33 fest mit 1 nF bestückt. Zeigt, wie viel vom Gegentaktsignal die Unsymmetrie des Layouts abstrahlt.
<pcb> darf eine https-Adresse sein (für den Vergleich mit einem früheren Stand).

Aufruf: model_eth.py <pcb> <outdir> --port 1 [--cable 1000] [--dry]   (--cable 0: ohne Kabel)"""
import sys, os, math, argparse, pickle, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '../skripte/gnd'), os.path.join(HERE, '../../../../../DOC/EMV-USB/sim')]
import geo
from shapely.geometry import LineString, Point
from shapely.ops import polygonize, unary_union
from CSXCAD import ContinuousStructure
from CSXCAD.SmoothMeshLines import SmoothMeshLines
from openEMS import openEMS
from openEMS.physical_constants import EPS0
from airmesh import extend, p_far, BOX
from raster import Grid, raster_layer, cells_to_polys, fracture, dilate

ap = argparse.ArgumentParser()
ap.add_argument('pcb'); ap.add_argument('out')
ap.add_argument('--port', type=int, default=1); ap.add_argument('--cable', type=float, default=1000.0)
ap.add_argument('--eps', type=float, default=4.5); ap.add_argument('--tand', type=float, default=0.02)
ap.add_argument('--gap', type=float, default=3.4, help='Abstand Hauptboard - Unterseite der Extension (mm)')
ap.add_argument('--link', default='', help='zusätzliche GND-Verbindung zum Hauptboard, x,y in mm')
ap.add_argument('--dump', default='', help='Frequenzen in MHz, z. B. 500,740: speichert das H-Feld um die Extension (Hf.h5) für stromkarte.py')
ap.add_argument('--pair', default='', choices=['', 'TX', 'RX'])
ap.add_argument('--fine', type=float, default=0.2); ap.add_argument('--coarse', type=float, default=0.5)
ap.add_argument('--fmax', type=float, default=1e9); ap.add_argument('--endcrit', type=float, default=1e-5)
ap.add_argument('--nrts', type=int, default=250000); ap.add_argument('--threads', type=int, default=4)
ap.add_argument('--margin', type=float, default=60.0); ap.add_argument('--dry', action='store_true')
a = ap.parse_args(); a.out = os.path.abspath(a.out); os.makedirs(a.out, exist_ok=True)
if a.pcb.startswith('https://'):
    import urllib.request
    a.pcb = urllib.request.urlretrieve(a.pcb, os.path.join(a.out, 'layout.kicad_pcb'))[0]

H, DZ = 1.545, 0.4
FINE_X, FINE_Y = [(137, 160)], [(93, 110)]
MAIN = (85.2, 81.9, 186.1, 122.0)                 # Kontur des Hauptboards, über J7/J1 ausgerichtet
JACK = (169.0, 73.7, 185.4, 89.9); JZ = (0.35, 13.25)  # Schirmblech der RJ45 (Datenblatt)
LUGS = [(168.135, 79.26), (186.265, 79.26)]
TUBE_X, TUBE_Z = (174.7, 179.7), (4.0, 9.0)       # Kabelschirm als Rechteckrohr
CHIP = (150.2, 97.3, 159.3, 106.3)                # Leadframe/Chipmasse von U3, DZ über F.Cu
CHIP_GND = [(155.5, 97.62), (158.91, 99.54), (158.91, 101.54), (158.91, 104.04), (156.0, 105.95), (153.0, 105.95), (150.59, 104.54)]
CAN = (163.8, 83.0, 179.8, 101.0); CAN_H = 3.1    # Schirmblech des ESP32-S3-WROOM-1 (auf GND), Höhe über dem Hauptboard
SIG = ('SCLK', 'GNDPWR'); GND = ('GND', 'GNDA', 'Net-(C33-Pad1)', 'Net-(D12-A2)')   # Knoten C33-R24: R24 ist im Modell überbrückt und steckt in der Beschaltung von Port 3
PAIR = {'TX': (('TR1', '16'), ('TR1', '14'), ('J2', '1'), ('J2', '2')), 'RX': (('TR1', '11'), ('TR1', '9'), ('J2', '3'), ('J2', '6'))}.get(a.pair)
if PAIR: SIG = (f'Net-(TR1-{a.pair}+)', f'Net-(TR1-{a.pair}-)', 'GNDPWR'); FINE_X, FINE_Y = [(137, 146), (168, 188)], [(86, 99), (107, 109)]

# ---------------- Kupfer
d = geo.load(a.pcb)
board = max(polygonize([LineString(e) for e in d['edge']]), key=lambda p: p.area)
gnd = {'F': [], 'B': []}; sig = {'F': {}, 'B': {}}
for n, l, p in d['zones']:
    if n in GND: gnd[l] += [q for q in getattr(p, 'geoms', [p]) if q.geom_type == 'Polygon']
    elif n in SIG: sig[l].setdefault(n, []).extend(q for q in getattr(p, 'geoms', [p]) if q.geom_type == 'Polygon')
for n, l, p, q, w in d['tracks']:
    g_ = LineString([p[:2], q[:2]]).buffer(w / 2, quad_segs=4)
    if n in GND: gnd[l].append(g_)
    elif n in SIG: sig[l].setdefault(n, []).append(g_)
pads = {}
for r, num, n, l, p, xy, th in d['pads']:
    pads.setdefault((r, num), xy)
    if n in GND: gnd[l].append(p)
    elif n in SIG: sig[l].setdefault(n, []).append(p)
x1, x2 = pads['R2', '1'], pads['R2', '2']; gnd['F'].append(LineString([x1, x2]).buffer(0.4))   # R2 0 Ohm
if ('R24', '1') in pads: gnd['F'].append(LineString([pads['R24', '1'], pads['R24', '2']]).buffer(0.8, cap_style=2))   # R24, siehe GND
for l in 'FB':
    u = unary_union(gnd[l]).buffer(0); gnd[l] = [q for q in getattr(u, 'geoms', [u]) if q.area > 1e-3]
bx0, by0, bx1, by1 = board.bounds
print('Platine', board.bounds, 'GND-Teile', len(gnd['F']), len(gnd['B']))

# ---------------- Gitter
def axis(lo, hi, fine, blo, bhi, extra, cmax):
    pts = [lo, hi, blo, bhi] + list(extra)
    for f0, f1 in fine: pts += list(np.arange(f0, f1 + 1e-9, a.fine))
    pts += [v for v in np.arange(blo, bhi + 1e-9, a.coarse) if not any(f0 - a.coarse < v < f1 + a.coarse for f0, f1 in fine)]
    keep = []
    for t in np.unique(np.round(pts, 4)):
        if not keep or t - keep[-1] >= 0.9 * a.fine: keep.append(t)
    keep = np.array(keep); out = [keep]                      # Lücken außerhalb der Platine weich auffüllen
    v = SmoothMeshLines(keep, cmax, 1.4)
    return extend(np.unique(np.round(v, 4)), a.margin)
yend = JACK[1] - a.cable if a.cable else JACK[1]
x = axis(MAIN[0], bx1, FINE_X, bx0, bx1, [], 3.0)
y = axis(yend, MAIN[3], FINE_Y, by0, by1, [JACK[1]], 10.0 if a.cable else 3.0)
z = np.unique(np.round(np.r_[-a.gap, np.linspace(-a.gap + CAN_H - 2.4, -a.gap + CAN_H, 4), 0, np.linspace(0, H, 5), H + DZ, H + np.array([1, 2, 3, 4, 5.25, 6.5, 7.75, 9, 11, 13.25])], 4))
z = extend(z, a.margin); g = Grid(x, y)

lay = {l: raster_layer(g, sig[l], gnd[l]) for l in 'FB'}; zl = {'F': H, 'B': 0.0}
FDTD = openEMS(EndCriteria=a.endcrit, NrTS=a.nrts); f0 = a.fmax / 2
FDTD.SetGaussExcite(f0, f0); FDTD.SetBoundaryCond(['PML_8'] * 6)
CSX = ContinuousStructure(); FDTD.SetCSX(CSX); mesh = CSX.GetGrid(); mesh.SetDeltaUnit(1e-3)
for k, v in zip('xyz', (x, y, z)): mesh.AddLine(k, v)
fr4 = CSX.AddMaterial('FR4', epsilon=a.eps, kappa=2 * math.pi * f0 * EPS0 * a.eps * a.tand)
bc = np.array(board.exterior.coords)[:-1]; fr4.AddLinPoly(points=[bc[:, 0], bc[:, 1]], norm_dir='z', elevation=0, length=H, priority=1)
pec = CSX.AddMetal('cu')
def B(p, q): pec.AddBox(list(p), list(q), priority=10)
def addpoly(p, zz):
    for q in fracture(p.simplify(0.002)):
        c = np.array(q.exterior.coords)[:-1]; pec.AddPolygon(points=[c[:, 0], c[:, 1]], norm_dir='z', elevation=zz, priority=10)
cells = {}
for l in 'FB':
    nets, gp = lay[l]
    for p in gp: addpoly(p, zl[l])
    for n, S in nets.items():
        cells[l, n] = S
        for p in cells_to_polys(g, S): addpoly(p, zl[l])
allsig = set().union(*cells.values()); near = dilate(allsig)
def nodecells(i, j): return {(i - 1, j - 1), (i, j - 1), (i - 1, j), (i, j)}
skip = 0
for n, vx, vy, *_ in d['vias']:
    i, j = g.nx(vx), g.ny(vy)
    if n in GND:
        if nodecells(i, j) & near: skip += 1; continue
    elif n in SIG:
        ok = lambda ii, jj: all(nodecells(ii, jj) & cells.get((l, n), set()) for l in 'FB')
        c = [(abs(g.x[ii] - vx) + abs(g.y[jj] - vy), ii, jj) for ii in range(i - 3, i + 4) for jj in range(j - 3, j + 4) if ok(ii, jj)]
        assert c, ('Via ohne Anschluss', n, vx, vy); _, i, j = min(c)
    else: continue
    B([g.x[i], g.y[j], 0], [g.x[i], g.y[j], H])
print('GND-Vias neben Signalen ausgelassen:', skip)

# ---------------- Hauptboard und Steckerstifte (Stift von unten durch das Loch, oben zum SMD-Pad)
zm, zt = -a.gap, H + DZ
B([MAIN[0], MAIN[1], zm], [MAIN[2], MAIN[3], zm])
B([CAN[0], CAN[1], zm], [CAN[2], CAN[3], zm + CAN_H])
def in_gnd(l, X, Y): return any(q.contains(Point(X, Y)) for q in lay[l][1])
def post(X, Y, z0, z1):
    i, j = g.nx(X), g.ny(Y); B([g.x[i], g.y[j], z0], [g.x[i], g.y[j], z1]); return i, j
def bridge(pts):                                   # Leiter in der Ebene zt entlang der Punkte
    n = [(g.nx(X), g.ny(Y)) for X, Y in pts]
    for (i, j), (k, m) in zip(n, n[1:]):
        B([g.x[i], g.y[j], zt], [g.x[k], g.y[j], zt]); B([g.x[k], g.y[j], zt], [g.x[k], g.y[m], zt])
z1p = z[np.searchsorted(z, zm + 1e-6)]             # Oberkante von Port 1
for hole, pad, start in (((140.38, 108.13), pads['J1', '9'], z1p), ((142.92, 108.13), pads['J1', '10'], zm),
                         ((142.92, 97.97), pads['C13', '2'], zm), ((140.38, 97.97), pads['C12', '2'], zm)):
    if PAIR and start != zm: continue
    for l in 'FB': assert not in_gnd(l, g.x[g.nx(hole[0])], g.y[g.ny(hole[1])]), ('Stift berührt GND', hole, l)
    post(*hole, start, zt); bridge([hole, pad]); post(*pad, H, zt)
    if start == zm: assert in_gnd('F', *pad), ('kein GND am Pad', pad)
if a.link:
    lx, ly = map(float, a.link.split(',')); assert in_gnd('B', g.x[g.nx(lx)], g.y[g.ny(ly)]); post(lx, ly, zm, H)
i9, j9 = g.nx(140.38), g.ny(108.13)
assert PAIR or nodecells(g.nx(pads['J1', '9'][0]), g.ny(pads['J1', '9'][1])) <= cells['F', 'SCLK']
# U3: Leadframe
i0, i1, j0, j1 = g.nx(CHIP[0]), g.nx(CHIP[2]), g.ny(CHIP[1]), g.ny(CHIP[3]); B([g.x[i0], g.y[j0], zt], [g.x[i1], g.y[j1], zt])
for p in CHIP_GND: assert in_gnd('F', *p), p; post(*p, H, zt)
# RJ45-Schirm, Laschen, Kabel
X0, Y0, X1, Y1 = JACK; za, zb = H + DZ, H + JZ[1]
B([X0, Y0, zb], [X1, Y1, zb])
for X in (X0, X1): B([X, Y0, za], [X, Y1, zb])
B([X0, Y0, za], [X1, Y0, zb])                      # Front: Steckerblech schließt den Schirm
for X, Y in LUGS:
    i, j = g.nx(X), g.ny(Y); assert nodecells(i, j) <= cells['F', 'GNDPWR']
    B([g.x[i], g.y[j], H], [g.x[i], g.y[j], za]); B([g.x[i], g.y[j], za], [X0 if X < 175 else X1, g.y[j], za])
if a.cable:
    for zz in TUBE_Z: B([TUBE_X[0], yend, H + zz], [TUBE_X[1], Y0, H + zz])
    for X in TUBE_X: B([X, yend, H + TUBE_Z[0]], [X, Y0, H + TUBE_Z[1]])

# ---------------- Ports
ports = []; pinfo = []
def lport(k, name, p, q, dr, R=50):
    ports.append(FDTD.AddLumpedPort(k, R, p, q, dr, excite=1.0 if k == a.port else 0)); pinfo.append((name, [float(v) for v in p], [float(v) for v in q]))
if PAIR:
    def pport(k, name, p, q):                      # Gegentaktport zwischen zwei Pads derselben Reihe, in x-Richtung
        j = g.ny((p[1] + q[1]) / 2); row = lambda n: [i for i, jj in cells['F', n] if jj == j]
        il = max(i for i in row(SIG[0]) if g.x[i] < (p[0] + q[0]) / 2) + 1; ir = min(i for i in row(SIG[1]) if g.x[i] > (p[0] + q[0]) / 2)
        assert ir > il and g.x[ir] - g.x[il] < 4, name; lport(k, name, [g.x[il], g.y[j], H], [g.x[ir], g.y[j + 1], H], 'x', 100)
    pport(1, 'TR1', pads[PAIR[0]], pads[PAIR[1]]); pport(2, 'J2', pads[PAIR[2]], pads[PAIR[3]])
else:
    lport(1, 'SCLK Hauptboard', [g.x[i9], g.y[j9], zm], [g.x[i9 + 1], g.y[j9 + 1], z1p], 'z')
    B([g.x[i9], g.y[j9], z1p], [g.x[i9 + 1], g.y[j9 + 1], z1p])
    px, py = next(p[5] for p in d['pads'] if p[0] == 'U3' and p[2] == 'SCLK')
    i, j = min(cells['F', 'SCLK'], key=lambda c: abs(g.x[c[0]] + g.x[c[0] + 1] - 2 * px) + abs(g.y[c[1]] + g.y[c[1] + 1] - 2 * py))
    lport(2, 'SCLK U3', [g.x[i], g.y[j], H], [g.x[i + 1], g.y[j + 1], zt], 'z')
c1, c2 = pads['C33', '1'], pads['C33', '2']; i = g.nx(c1[0]); jm = g.ny((c1[1] + c2[1]) / 2); xc = (g.x[i] + g.x[i + 1]) / 2   # C33 steht senkrecht, GND unten
jg = jm
while not in_gnd('F', xc, (g.y[jg] + g.y[jg + 1]) / 2): jg += 1
jp = jm
while (i, jp - 1) not in cells['F', 'GNDPWR']: jp -= 1
assert g.y[jg] - g.y[jp] < 4, 'C33-Lücke'
if PAIR:
    CSX.AddLumpedElement('C33', ny='y', caps=True, C=1e-9, **(dict(R=100.0, LEtype=1) if ('R24', '1') in pads else {})).AddBox([g.x[i], g.y[jp], H], [g.x[i + 1], g.y[jg], H], priority=5)
else: lport(3, 'C33', [g.x[i], g.y[jg], H], [g.x[i + 1], g.y[jp], H], 'y')
print('Ports', pinfo)

ncell = len(x) * len(y) * len(z); print(f'Gitter {len(x)} x {len(y)} x {len(z)} = {ncell/1e6:.2f} Mio Zellen, kleinste Zelle {min(np.diff(x).min(), np.diff(y).min(), np.diff(z).min()):.3f}', flush=True)
freqs = np.arange(40e6, 961e6, 20e6)               # Oberwellen von 20 MHz
lo = [MAIN[0], yend, zm]; hi = [bx1, MAIN[3], zb]
nf2ff = FDTD.CreateNF2FFBox(start=[v - BOX for v in lo], stop=[v + BOX for v in hi], frequency=freqs)
if a.dump:
    CSX.AddDump('Hf', dump_type=11, dump_mode=2, file_type=1, frequency=[float(v) * 1e6 for v in a.dump.split(',')]).AddBox([bx0 - 3, JACK[1] - 1, zm], [bx1 + 1, by1 + 3, H + 2.01])
pickle.dump(dict(x=x, y=y, z=z, sigcells=cells, gnd={l: lay[l][1] for l in 'FB'}, ports=pinfo, board=board), open(os.path.join(a.out, 'geom.pkl'), 'wb'))
CSX.Write2XML(os.path.join(a.out, 'model.xml'))
if a.dry: sys.exit(0)
ZR = 100 if PAIR else 50
t0 = time.time(); FDTD.Run(a.out, verbose=1, cleanup=True, numThreads=a.threads); trun = time.time() - t0
res = dict(cable=a.cable, pair=a.pair, eps=a.eps, tand=a.tand, gap=a.gap, port=a.port, trun=trun, ncell=ncell, ports=pinfo)
f = np.linspace(5e6, a.fmax, 400); res['f'] = f
for k, p in enumerate(ports, 1):
    p.CalcPort(a.out, f, ref_impedance=ZR); res[f'a{k}'] = p.uf_inc / ZR**.5; res[f'b{k}'] = p.uf_ref / ZR**.5
th = np.arange(0, 181, 5.0); ph = np.arange(0, 360, 5.0)
# center in Metern (nicht in Zeichnungseinheiten): bestimmt auch die Flächennormalen
r = nf2ff.CalcNF2FF(a.out, freqs, th, ph, center=np.array([(p + q) / 2 for p, q in zip(lo, hi)]) * 1e-3, read_cached=False)
res.update(ff_f=freqs, theta=th, phi=ph, E_theta=np.array(r.E_theta), E_phi=np.array(r.E_phi), Prad=np.array(r.Prad), r_ff=1.0)
res['Pfar'] = p_far(th, ph, res['E_theta'], res['E_phi']); print('Pfar/Prad', np.round(res['Pfar'] / res['Prad'], 2).tolist())
for k, p in enumerate(ports, 1):
    p.CalcPort(a.out, freqs, ref_impedance=ZR); res[f'aff{k}'] = p.uf_inc / ZR**.5; res[f'bff{k}'] = p.uf_ref / ZR**.5
pickle.dump(res, open(os.path.join(a.out, 'result.pkl'), 'wb')); print(f'fertig: FDTD {trun:.0f} s', flush=True)
