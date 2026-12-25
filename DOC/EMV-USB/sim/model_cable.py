"""Wie model.py, zusätzlich ein USB-Kabel an J2 (Schirm, D+, D-, GND innen) und der Schirmwiderstand R60 als Port.
Kabel: --cable mm lang, verlässt die Platine an der Oberkante (-y). Am fernen Ende D+/D- mit 45 Ohm gegen die
Kabelmasse, Kabelmasse und Schirm dort verbunden (Host). Ports: U1 D+, U1 D-, R60 (Schirm -> GND).
Ursprüngliche Beschreibung model.py:
Generisches openEMS-Modell für Leitungen auf einer 2-Lagen-Platine (KiCad-.kicad_pcb).
Kupfer: GND-Füllungen + gewählte Netze (gerastert), Vias als PEC-Linien, FR4-Kern, Lumped Ports.
Ein Lauf = ein Port angeregt, alle anderen 50 Ohm. Fernfeld (NF2FF) und Portwellen werden gespeichert,
damit beliebige Abschlüsse später per Superposition nachgerechnet werden können (post.py).

Aufruf: model.py <pcb> <outdir> --cfg km271_usb --eps 4.5 --tand 0.02 --port 1 [--dry]"""
import sys, os, math, argparse, pickle, time, importlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from CSXCAD import ContinuousStructure
from CSXCAD.SmoothMeshLines import SmoothMeshLines
from openEMS import openEMS
from openEMS.physical_constants import EPS0
from pcbgeo import load_board
from airmesh import extend, p_far, BOX
from raster import Grid, raster_layer, cells_to_polys, fracture, dilate

ap = argparse.ArgumentParser()
ap.add_argument('pcb'); ap.add_argument('out')
ap.add_argument('--cfg', default='km271_usb_cable')
ap.add_argument('--eps', type=float, default=4.5); ap.add_argument('--tand', type=float, default=0.02)
ap.add_argument('--port', type=int, default=1); ap.add_argument('--dry', action='store_true')
ap.add_argument('--fine', type=float, default=0.2); ap.add_argument('--coarse', type=float, default=0.5)
ap.add_argument('--fmax', type=float, default=1e9); ap.add_argument('--nf', type=int, default=40)
ap.add_argument('--endcrit', type=float, default=1e-5); ap.add_argument('--threads', type=int, default=4)
ap.add_argument('--margin', type=float, default=60.0); ap.add_argument('--nrts', type=int, default=1000000)
ap.add_argument('--cable', type=float, default=1000.0); ap.add_argument('--fstep', type=float, default=6e6)
a = ap.parse_args(); a.out = os.path.abspath(a.out)      # openEMS wechselt in den Simulationsordner
C = importlib.import_module(a.cfg)
H = C.H
os.makedirs(a.out, exist_ok=True)

G = load_board(a.pcb, C.NETS, C.BRIDGES, C.ALIAS)
bxmin, bymin, bxmax, bymax = G['board'].bounds
YEND = C.CABLE_Y0 - a.cable           # fernes Kabelende
ymin_dom = YEND - 2

# ---------------- Gitter
def axis(lo, hi, fine):
    pts = [lo, hi]
    for a0, a1 in fine: pts += list(np.round(np.arange(a0, a1 + 1e-9, a.fine), 4))
    for v in np.arange(lo, hi + 1e-9, a.coarse):
        if not any(a0 - a.coarse < v < a1 + a.coarse for a0, a1 in fine): pts.append(v)
    v = np.unique(np.round(pts, 4))
    v = SmoothMeshLines(v, 4.0, 1.3)
    keep = [v[0]]
    for t in v[1:]:
        if t - keep[-1] >= 0.9 * a.fine: keep.append(t)
    return extend(keep, a.margin)
def axis2(lo, hi, fine, extra):
    pts = [lo, hi] + list(extra)
    for a0, a1 in fine: pts += list(np.round(np.arange(a0, a1 + 1e-9, a.fine), 4))
    for v in np.arange(lo, hi + 1e-9, a.coarse):
        if not any(a0 - a.coarse < v < a1 + a.coarse for a0, a1 in fine): pts.append(v)
    v = np.unique(np.round(pts, 4))
    v = SmoothMeshLines(v, 5.0, 1.3)
    keep = [v[0]]
    for t in v[1:]:
        if t - keep[-1] >= 0.9 * a.fine: keep.append(t)
    return extend(keep, a.margin)
x = axis(bxmin, bxmax, C.FINE_X)
y = axis2(bymin, bymax, C.FINE_Y, [ymin_dom, YEND, YEND + 2, C.CABLE_Y0 - 2])
zp = H + C.DZ
z = SmoothMeshLines(np.unique(np.round(np.r_[np.linspace(0, H, 5), zp, H + C.TUBE_Z[0], H + C.TUBE_Z[1], H + C.GND_STRIP[2],
                                             H + C.SIG_Z, H + C.RECEP_Z], 4)), 1.0, 1.4)
z = extend(z, a.margin)
g = Grid(x, y)

# ---------------- Rastern
lay = {}
for L in ('F.Cu', 'B.Cu'):
    lay[L] = raster_layer(g, G['sig'][L], G['gnd'][L])

FDTD = openEMS(EndCriteria=a.endcrit, NrTS=a.nrts)
f0 = a.fmax / 2; FDTD.SetGaussExcite(f0, f0)
FDTD.SetBoundaryCond(['PML_8'] * 6)
CSX = ContinuousStructure(); FDTD.SetCSX(CSX)
mesh = CSX.GetGrid(); mesh.SetDeltaUnit(1e-3)
mesh.AddLine('x', x); mesh.AddLine('y', y); mesh.AddLine('z', z)

kappa = 2 * math.pi * f0 * EPS0 * a.eps * a.tand          # tan d gilt exakt bei fmax/2
fr4 = CSX.AddMaterial('FR4', epsilon=a.eps, kappa=kappa)
bx = np.array(G['board'].exterior.coords)[:-1]
fr4.AddLinPoly(points=[bx[:, 0], bx[:, 1]], norm_dir='z', elevation=0, length=H, priority=1)
air = CSX.AddMaterial('cutout', epsilon=1.0)
for h in G['holes']:
    hb = h.bounds; air.AddBox([hb[0], hb[1], 0], [hb[2], hb[3], H], priority=2)

pec = CSX.AddMetal('cu')
zl = {'F.Cu': H, 'B.Cu': 0.0}
def addpoly(p, zz):
    for q in fracture(p.simplify(0.002)):
        c = np.array(q.exterior.coords)[:-1]
        pec.AddPolygon(points=[c[:, 0], c[:, 1]], norm_dir='z', elevation=zz, priority=10)
sigcells = {}
for L in ('F.Cu', 'B.Cu'):
    nets, gnd = lay[L]
    for p in gnd: addpoly(p, zl[L])
    for n, S in nets.items():
        sigcells[(L, n)] = S
        for p in cells_to_polys(g, S): addpoly(p, zl[L])

# Vias: auf Gitterknoten schieben; GND-Vias, die dabei Signalzellen berühren, entfallen
def node_cells(i, j): return {(i - 1, j - 1), (i, j - 1), (i - 1, j), (i, j)}
allsig = set().union(*sigcells.values())
near = dilate(allsig, 1)
skipped = 0
for n, (vx, vy) in G['vias']:
    i, j = g.nx(vx), g.ny(vy)
    n2 = C.ALIAS.get(n, n)
    if n == 'GND':
        if node_cells(i, j) & near: skipped += 1; continue
    else:
        def ok(ii, jj): return all(node_cells(ii, jj) & sigcells.get((L, n2), set()) for L in ('F.Cu', 'B.Cu'))
        if not ok(i, j):
            cand = [(abs(g.x[ii] - vx) + abs(g.y[jj] - vy), ii, jj) for ii in range(i - 3, i + 4) for jj in range(j - 3, j + 4) if ok(ii, jj)]
            if not cand: print('WARN Signal-Via ohne Anschluss', n, vx, vy); continue
            _, i, j = min(cand)
    pec.AddBox([g.x[i], g.y[j], 0], [g.x[i], g.y[j], H], priority=10)
print('GND-Vias wegen Signalnähe ausgelassen:', skipped)

# Referenzplatten (Stecker, Modul-GND) mit PEC-Stiften zu den GND-Pads
for pl in C.PLATES:
    pb = pl['box']
    i0, i1, j0, j1 = g.nx(pb[0]), g.nx(pb[2]), g.ny(pb[1]), g.ny(pb[3])
    pec.AddBox([g.x[i0], g.y[j0], zp], [g.x[i1], g.y[j1], zp], priority=10)
    for gx_, gy_ in pl['gnd']:
        gi, gj = g.nx(gx_), g.ny(gy_)
        pec.AddBox([g.x[gi], g.y[gj], H], [g.x[gi], g.y[gj], zp], priority=10)

# Ports: auf die nächstgelegene Zelle des Netzes (F.Cu) legen
ports = []; pinfo = []
for k, (name, net, px, py) in enumerate(C.PORTS, 1):
    if net == 'R60':
        # in der Ebene F.Cu: rechteste SH-Zelle in der Zeile von R60, Port über die 1-Zellen-Lücke zur GND-Fläche
        S = sigcells[('F.Cu', 'SH')]; j = g.ny(py)
        row = [c for c in S if c[1] == j and abs(g.x[c[0]] - px) < 1.5]
        i = max(row)[0] + 1
        from shapely.geometry import Point
        k2 = i
        while not any(q.contains(Point((g.x[k2] + g.x[k2 + 1]) / 2, (g.y[j] + g.y[j + 1]) / 2)) for q in lay['F.Cu'][1]):
            k2 += 1; assert k2 - i < 10, 'R60: keine GND-Fläche'
        print(f'R60-Port x {g.x[i]:.2f}..{g.x[k2]:.2f}')
        ports.append(FDTD.AddLumpedPort(k, 50, [g.x[i], g.y[j], H], [g.x[k2], g.y[j + 1], H], 'x', excite=1.0 if k == a.port else 0))
        pinfo.append((name, float(g.x[i]), float(g.y[j]))); continue
    S = sigcells[('F.Cu', net)]
    i, j = min(S, key=lambda c: abs((g.x[c[0]] + g.x[c[0] + 1]) / 2 - px) + abs((g.y[c[1]] + g.y[c[1] + 1]) / 2 - py))
    z1, z2 = H, zp
    ports.append(FDTD.AddLumpedPort(k, 50, [g.x[i], g.y[j], z1], [g.x[i + 1], g.y[j + 1], z2], 'z', excite=1.0 if k == a.port else 0))
    pinfo.append((name, float(g.x[i]), float(g.y[j])))
print('Ports', pinfo)

# ---------------- Kabel und Buchsenschirm
def nodes_in(cells, px, py):
    cand = [(abs(g.x[i] - px) + abs(g.y[j] - py), i, j) for i in range(g.nx(px) - 3, g.nx(px) + 4) for j in range(g.ny(py) - 3, g.ny(py) + 4)
            if node_cells(i, j) <= cells]
    _, i, j = min(cand); return i, j
gndF = set()
from shapely.geometry import Point
def in_gnd(i, j): return any(q.contains(Point(g.x[i], g.y[j])) for q in lay['F.Cu'][1])
rz = H + C.RECEP_Z; t0z, t1z = H + C.TUBE_Z[0], H + C.TUBE_Z[1]
rx0, ry0, rx1, ry1 = C.RECEP
pec.AddBox([rx0, ry0, rz], [rx1, ry1, rz], priority=10)                         # Deckel
for xx in (rx0, rx1): pec.AddBox([xx, ry0, H + 0.4], [xx, ry1, rz], priority=10)  # Seitenwände
for px, py in C.SHIELD_PADS:                                                    # Lötfahnen auf die Schirmpads
    i, j = nodes_in(sigcells[('F.Cu', 'SH')], px, py)
    pec.AddBox([g.x[i], g.y[j], H], [g.x[i], g.y[j], H + 0.4], priority=10)
    pec.AddBox([g.x[i], g.y[j], H + 0.4], [rx0 if px < (rx0 + rx1) / 2 else rx1, g.y[j], H + 0.4], priority=10)
tx0, tx1 = C.TUBE_X; Y0 = C.CABLE_Y0
for zz in (t0z, t1z): pec.AddBox([tx0, YEND, zz], [tx1, Y0, zz], priority=10)    # Kabelschirm (Rechteckrohr)
for xx in (tx0, tx1): pec.AddBox([xx, YEND, t0z], [xx, Y0, t1z], priority=10)
pec.AddBox([tx0, ry0, t1z], [tx1, ry0 + 1.0, rz], priority=10)                  # Steckerkontakt Schirm <-> Buchse
pec.AddBox([tx0, YEND - 2, t0z], [tx1, YEND - 2, t1z], priority=10)             # Endkappe (Host-Masse)
term = []
gx0, gx1, gzr = C.GND_STRIP; gz = H + gzr; sz = H + C.SIG_Z
pec.AddBox([gx0, YEND - 2, gz], [gx1, C.STRIP_Y1, gz], priority=10)              # GND-Band, am Host-Ende an der Kappe
for name, net, px, py, sx in C.WIRES:
    if net == 'GND':
        i, j = g.nx(px), g.ny(py); assert in_gnd(i, j), 'GND-Pad J2'
        pec.AddBox([g.x[i], g.y[j], H], [g.x[i], g.y[j], gz], priority=10)
        pec.AddBox([g.x[i], C.STRIP_Y1, gz], [g.x[i], g.y[j], gz], priority=10)
        continue
    i, j = nodes_in(sigcells[('F.Cu', net)], px, py)
    pec.AddBox([g.x[i], g.y[j], H], [g.x[i], g.y[j], sz], priority=10)          # Stift vom Pad
    pec.AddBox([sx[0], YEND, sz], [sx[1], g.y[j], sz], priority=10)             # Band
    el = CSX.AddLumpedElement(f'R_{name}', ny='y', caps=True, R=C.R_FAR)
    el.AddBox([sx[0], YEND - 2, sz], [sx[1], YEND, sz], priority=10); term.append(name)
print('Kabel', a.cable, 'mm, Abschluss fern', term, C.R_FAR, 'Ohm')

ncell = len(x) * len(y) * len(z)
print(f'Gitter {len(x)} x {len(y)} x {len(z)} = {ncell/1e6:.2f} Mio Zellen', flush=True)
freqs = np.arange(30e6, a.fmax + 1, a.fstep)   # alle Harmonischen des 6-MHz-Musters
nf2ff = FDTD.CreateNF2FFBox(start=[bxmin - BOX, ymin_dom - BOX, -BOX], stop=[bxmax + BOX, bymax + BOX, H + C.RECEP_Z + BOX], frequency=freqs)
pickle.dump(dict(x=x, y=y, z=z, sigcells=sigcells, gnd={L: lay[L][1] for L in lay}, ports=pinfo, board=G['board'], holes=G['holes']),
            open(os.path.join(a.out, 'geom.pkl'), 'wb'))
if a.dry:
    CSX.Write2XML(os.path.join(a.out, 'model.xml')); sys.exit(0)

t0 = time.time()
FDTD.Run(a.out, verbose=1, cleanup=True, numThreads=a.threads)
trun = time.time() - t0
res = {'cable': a.cable, 'eps': a.eps, 'tand': a.tand, 'port': a.port, 'trun': trun, 'ncell': ncell, 'ports': pinfo}
f = np.linspace(5e6, a.fmax, 400); res['f'] = f
for k, p in enumerate(ports, 1):
    p.CalcPort(a.out, f, ref_impedance=50)
    res[f'a{k}'] = p.uf_inc / np.sqrt(50); res[f'b{k}'] = p.uf_ref / np.sqrt(50)
th = np.arange(0, 181, 5.0); ph = np.arange(0, 360, 5.0)
t1 = time.time()
# center in Metern (nicht in Zeichnungseinheiten): bestimmt auch die Flächennormalen
r = nf2ff.CalcNF2FF(a.out, freqs, th, ph, center=np.array([(bxmin + bxmax) / 2, (ymin_dom + bymax) / 2, H / 2]) * 1e-3, read_cached=False)
res.update(ff_f=freqs, theta=th, phi=ph, E_theta=np.array(r.E_theta), E_phi=np.array(r.E_phi), Prad=np.array(r.Prad), r_ff=1.0)
res['Pfar'] = p_far(th, ph, res['E_theta'], res['E_phi'])   # muss zu Prad (Poynting durch die Fläche) passen
print('Pfar/Prad', np.round(res['Pfar'] / res['Prad'], 2).tolist())
for k, p in enumerate(ports, 1):
    p.CalcPort(a.out, freqs, ref_impedance=50)
    res[f'aff{k}'] = p.uf_inc / np.sqrt(50); res[f'bff{k}'] = p.uf_ref / np.sqrt(50)
res['tnf'] = time.time() - t1
pickle.dump(res, open(os.path.join(a.out, 'result.pkl'), 'wb'))
print(f'fertig: FDTD {trun:.0f} s, NF2FF {res["tnf"]:.0f} s', flush=True)
