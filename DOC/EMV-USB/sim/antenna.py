"""Abstrahlung der Modulantenne (ESP32-S3-WROOM-1) auf der KM271-WiFi-Platine, openEMS.

Antennenstruktur nach dem Lagenbild des Moduls (Standard, --legs 0) oder, zum Vergleich, eine
parametrische Meander-Inverted-F-Antenne (MIFA) in der 18 x 6 mm großen Antennenzone des Moduls,
deren Länge auf 2,44 GHz abgestimmt wird (--legs/--leg). Das Richtdiagramm wird bei dieser Bauform
vor allem von den Masseströmen auf Modul und Hauptplatine bestimmt, die realitätsnah sind:
  - Hauptplatine: Kontur, GND-Füllungen beider Lagen (aus .kicad_pcb), GND-Vias, FR4
  - Modul: Träger 0,8 mm FR4, GND-Fläche oben bis zur Antennenkante, Schirmblech als PEC-Quader,
    über Pin 1/40/EP mit der Hauptplatinen-Masse verbunden
Signalleitungen der Hauptplatine sind nicht enthalten.

Aufruf: antenna.py <pcb> <outdir> [--legs 0 | --legs 4 --leg 3.8 --tail 0] [--free] [--dry]"""
import sys, os, math, argparse, pickle, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from CSXCAD import ContinuousStructure
from CSXCAD.SmoothMeshLines import SmoothMeshLines
from openEMS import openEMS
from openEMS.physical_constants import EPS0
from shapely.geometry import box
from shapely.ops import unary_union
from pcbgeo import load_board
from airmesh import extend, p_far, BOX
from raster import fracture

ap = argparse.ArgumentParser()
ap.add_argument('pcb'); ap.add_argument('out')
ap.add_argument('--eps', type=float, default=4.5); ap.add_argument('--tand', type=float, default=0.02)
ap.add_argument('--legs', type=int, default=0); ap.add_argument('--leg', type=float, default=3.8)
ap.add_argument('--tail', type=float, default=0.0); ap.add_argument('--free', action='store_true',
                help='nur Modul ohne Hauptplatine (Vergleich)')
ap.add_argument('--tandm', type=float, default=0.015, help='tan d Modulträger')
ap.add_argument('--fine', type=float, default=0.25); ap.add_argument('--coarse', type=float, default=1.5)
ap.add_argument('--margin', type=float, default=60.0); ap.add_argument('--threads', type=int, default=4)
ap.add_argument('--nrts', type=int, default=400000); ap.add_argument('--endcrit', type=float, default=1e-5); ap.add_argument('--dry', action='store_true')
a = ap.parse_args(); a.out = os.path.abspath(a.out)      # openEMS wechselt in den Simulationsordner
os.makedirs(a.out, exist_ok=True)

H = 1.51; HM = 0.8; HS = 3.1             # Kern Hauptplatine, Modulträger, Modul gesamt (Datenblatt 3,1 mm)
MX0, MX1, MY0, MY1 = 147.58, 165.58, 84.13, 109.63   # Modulumriss (U1 at 156.58/96.88, 18 x 25.5)
YG = 90.13                                # Modul-GND-Kante = Beginn Antennenzone (6 mm)
SH = (148.6, 91.0, 164.6, 108.6)          # Schirmblech
GNDPINS = [(147.83, 91.62), (165.33, 91.62), (155.08, 99.34), (153.68, 98.64), (156.48, 100.04)]
zt = H + HM

# ---------------- Antenne
W = 0.75
if a.legs > 0:   # parametrische Ersatz-MIFA (Abstimmstudie)
    W = 0.5; ytop = YG - 5.3
    xs, xf = 148.4, 150.0
    segs = [box(xs, ytop, xs + W, YG), box(xf, ytop, xf + W, YG - 0.5)]
    xm = 152.0; p = 1.5
    segs.append(box(xs, ytop, xm + W, ytop + W))
    ybot = ytop + a.leg
    for k in range(a.legs):
        x0 = xm + k * p
        segs.append(box(x0, ytop, x0 + W, ybot))
        yy = ybot - W if k % 2 == 0 else ytop
        if k < a.legs - 1: segs.append(box(x0, yy, x0 + p + W, yy + W))
    xe = xm + (a.legs - 1) * p
    yy = ybot - W if (a.legs - 1) % 2 == 0 else ytop
    if a.tail > 0: segs.append(box(xe, yy, xe + W + a.tail, yy + W))
else:            # WROOM-1-Antenne nach Lagenbild des Moduls (mm ab linker/oberer Modulkante, +-0,1 mm)
    R = [(1.4, 0.5, 2.15, 4.7),     # offenes Ende links
         (1.4, 0.5, 4.4, 1.25), (3.65, 0.5, 4.4, 3.9), (3.65, 3.15, 6.6, 3.9),
         (5.85, 0.5, 6.6, 3.9), (5.85, 0.5, 9.0, 1.25), (8.25, 0.5, 9.0, 3.9),
         (8.25, 3.15, 11.5, 3.9), (10.75, 0.5, 11.5, 3.9),
         (10.75, 0.5, 15.7, 1.25),  # Dach
         (14.95, 0.5, 15.7, 6.0)]   # Kurzschluss zur GND-Kante
    xf0 = 12.7                      # Speiseschenkel 12,7-13,45, Port im Spalt 0,5 mm an der GND-Kante
    R.append((xf0, 0.5, xf0 + W, 5.5))
    segs = [box(MX0 + r[0], MY0 + r[1], MX0 + r[2], MY0 + r[3]) for r in R]
    xf = MX0 + xf0
ant = unary_union(segs)
print(f'Antenne: Fläche {ant.area:.1f} mm², x {ant.bounds[0]:.2f}..{ant.bounds[2]:.2f}, y {ant.bounds[1]:.2f}..{ant.bounds[3]:.2f}')
assert ant.bounds[2] < MX1 - 0.2 and ant.bounds[1] > MY0 + 0.2

# ---------------- Hauptplatine
G = load_board(a.pcb, [], None, {})
brd = G['board']
bx0, by0, bx1, by1 = brd.bounds if not a.free else (MX0, MY0, MX1, MY1)

# ---------------- Gitter
def axis(lo, hi, flo, fhi, extra):
    pts = [lo, hi] + list(np.arange(lo, hi + 1e-9, a.coarse)) + list(extra)
    pts = [v for v in pts if not (flo - a.coarse < v < fhi + a.coarse)]
    pts += list(np.arange(flo, fhi + 1e-9, a.fine))
    v = SmoothMeshLines(np.unique(np.round(pts, 3)), 3.0, 1.3)
    keep = [v[0]]
    for t in v[1:]:
        if t - keep[-1] >= 0.6 * a.fine: keep.append(t)
    return extend(keep, a.margin)
ex = set(); ey = set()
for s in segs: ex |= {round(s.bounds[0], 3), round(s.bounds[2], 3)}; ey |= {round(s.bounds[1], 3), round(s.bounds[3], 3)}
x = axis(min(bx0, MX0), max(bx1, MX1), MX0 - 1, MX1 + 1, ex | {MX0, MX1, SH[0], SH[2]})
y = axis(min(by0, MY0), max(by1, MY1), MY0 - 1, YG + 1.5, ey | {MY0, MY1, YG, SH[1], SH[3]})
z = np.r_[np.linspace(0, H, 4), np.linspace(H, zt, 4), H + HS]
z = extend(SmoothMeshLines(np.unique(np.round(z, 3)), 1.0, 1.4), a.margin)

f0, fc = 2.45e9, 1.0e9
FDTD = openEMS(EndCriteria=a.endcrit, NrTS=a.nrts)
FDTD.SetGaussExcite(f0, fc)
FDTD.SetBoundaryCond(['PML_8'] * 6)
CSX = ContinuousStructure(); FDTD.SetCSX(CSX)
mesh = CSX.GetGrid(); mesh.SetDeltaUnit(1e-3)
mesh.AddLine('x', x); mesh.AddLine('y', y); mesh.AddLine('z', z)

kap = lambda e, t: 2 * math.pi * f0 * EPS0 * e * t
fr4 = CSX.AddMaterial('FR4', epsilon=a.eps, kappa=kap(a.eps, a.tand))
fr4m = CSX.AddMaterial('FR4mod', epsilon=4.4, kappa=kap(4.4, a.tandm))
pec = CSX.AddMetal('cu')
def addpoly(pg, zz, pr=10):
    for q in fracture(pg.simplify(0.05)):
        c = np.array(q.exterior.coords)[:-1]
        pec.AddPolygon(points=[c[:, 0], c[:, 1]], norm_dir='z', elevation=zz, priority=pr)

if not a.free:
    c = np.array(brd.exterior.coords)[:-1]
    fr4.AddLinPoly(points=[c[:, 0], c[:, 1]], norm_dir='z', elevation=0, length=H, priority=1)
    air = CSX.AddMaterial('cutout', epsilon=1.0)
    for h in G['holes']:
        hb = h.bounds; air.AddBox([hb[0], hb[1], 0], [hb[2], hb[3], H], priority=2)
    for L, zz in (('F.Cu', H), ('B.Cu', 0.0)):
        gu = unary_union(G['gnd'][L]).intersection(brd)
        for pg in getattr(gu, 'geoms', [gu]):
            if pg.geom_type == 'Polygon' and pg.area > 0.5: addpoly(pg, zz)
    nv = 0
    for n, (vx, vy) in G['vias']:
        if n != 'GND': continue
        i, j = np.argmin(abs(x - vx)), np.argmin(abs(y - vy))
        pec.AddBox([x[i], y[j], 0], [x[i], y[j], H], priority=10); nv += 1
    print('GND-Vias', nv)
    for gx, gy in GNDPINS:                 # Modul-GND <-> Hauptplatine
        i, j = np.argmin(abs(x - gx)), np.argmin(abs(y - gy))
        pec.AddBox([x[i], y[j], H], [x[i], y[j], zt], priority=10)

fr4m.AddBox([MX0, MY0, H], [MX1, MY1, zt], priority=3)
pec.AddBox([MX0, YG, zt], [MX1, MY1, zt], priority=10)                  # Modul-GND (oben)
pec.AddBox([SH[0], SH[1], zt], [SH[2], SH[3], H + HS], priority=10)    # Schirmblech
if a.free: pec.AddBox([MX0, YG, H], [MX1, MY1, H], priority=10)
addpoly(ant, zt)
port = FDTD.AddLumpedPort(1, 50, [xf, YG - 0.5, zt], [xf + W, YG, zt], 'y', excite=1.0)

ncell = len(x) * len(y) * len(z)
print(f'Gitter {len(x)} x {len(y)} x {len(z)} = {ncell/1e6:.2f} Mio Zellen', flush=True)
fff = np.array([2.412e9, 2.442e9, 2.472e9])
nf2ff = FDTD.CreateNF2FFBox(start=[min(bx0, MX0) - BOX, min(by0, MY0) - BOX, -BOX], stop=[max(bx1, MX1) + BOX, max(by1, MY1) + BOX, H + HS + BOX],
                            frequency=fff)
pickle.dump(dict(ant=ant, segs=segs, board=brd, x=x, y=y, z=z, free=a.free), open(os.path.join(a.out, 'geom.pkl'), 'wb'))
if a.dry:
    CSX.Write2XML(os.path.join(a.out, 'model.xml')); sys.exit(0)

t0 = time.time()
FDTD.Run(a.out, verbose=1, cleanup=True, numThreads=a.threads)
res = dict(trun=time.time() - t0, ncell=ncell, legs=a.legs, leg=a.leg, tail=a.tail, eps=a.eps, tand=a.tand, free=a.free)
f = np.linspace(1.6e9, 3.3e9, 341)
port.CalcPort(a.out, f, ref_impedance=50)
res.update(f=f, s11=port.uf_ref / port.uf_inc, zin=port.uf_tot / port.if_tot)
port.CalcPort(a.out, fff, ref_impedance=50)
res['Pacc'] = np.real(port.P_acc); res['Pinc'] = np.real(port.P_inc)
th = np.arange(0, 181, 3.0); ph = np.arange(0, 360, 3.0)
cen = [(min(bx0, MX0) + max(bx1, MX1)) / 2, (min(by0, MY0) + max(by1, MY1)) / 2, H]
# center in Metern (nicht in Zeichnungseinheiten): bestimmt auch die Flächennormalen
r = nf2ff.CalcNF2FF(a.out, fff, th, ph, center=np.array(cen) * 1e-3, read_cached=False)
res.update(ff_f=fff, theta=th, phi=ph, E_theta=np.array(r.E_theta), E_phi=np.array(r.E_phi),
           Prad=np.array(r.Prad), Dmax=np.array(r.Dmax), center=cen)
res['Pfar'] = p_far(th, ph, res['E_theta'], res['E_phi'])
print('Pfar/Pacc', np.round(res['Pfar'] / res['Pacc'], 3), 'Prad/Pacc', np.round(res['Prad'] / res['Pacc'], 3))
pickle.dump(res, open(os.path.join(a.out, 'result.pkl'), 'wb'))
print(f'fertig: FDTD {res["trun"]:.0f} s', flush=True)
