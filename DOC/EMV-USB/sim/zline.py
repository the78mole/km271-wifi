"""Leitungsimpedanz entlang eines Leiterpaars aus 2D-Querschnitten (quasistatisch, Finite Volumen).
Generisch: braucht nur Polygone je Lage (Signal +, Signal -, GND) und den Lagenaufbau.
zline.py <pcb> <out> [--cfg km271_usb]"""
import sys, os, math, argparse, importlib, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scipy.sparse as sp, scipy.sparse.linalg as spl
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from pcbgeo import load_board, parse, find, get, xy

EPS0 = 8.854e-12; C0 = 299792458.0

def axis(fine_lo, fine_hi, d, lo, hi, g=1.25, dmax=0.5):
    v = list(np.arange(fine_lo, fine_hi + 1e-9, d))
    x, s = fine_hi, d
    while x < hi: s = min(s * g, dmax); x += s; v.append(x)
    x, s = fine_lo, d
    while x > lo: s = min(s * g, dmax); x -= s; v.insert(0, x)
    return np.array(v)

class Section:
    """Querschnitt: Leiter als Intervalle je Lage, Dielektrikum 0..H."""
    def __init__(s, H, eps, t=0.035):
        s.H, s.eps = H, eps
        s.x = axis(-2.0, 2.0, 0.025, -7, 7)
        zf = np.r_[np.linspace(-0.2, 0, 5)[:-1], np.linspace(0, H, 41), np.linspace(H, H + 0.3, 7)[1:]]
        lo = list(zf); z, st = zf[0], zf[1] - zf[0]
        while z > -7: st = min(st * 1.25, 0.5); z -= st; lo.insert(0, z)
        z, st = zf[-1], zf[-1] - zf[-2]
        hi = []
        while z < H + 7: st = min(st * 1.25, 0.5); z += st; hi.append(z)
        s.z = np.array(lo + hi)
        s.izF = int(np.argmin(abs(s.z - H))); s.izB = int(np.argmin(abs(s.z - 0)))
    def solve(s, cond, eps_on=True):
        """cond: {name: [(layer, x0, x1)]}, 'gnd' = 0 V. Rückgabe Maxwell-Kapazitätsmatrix (F/m) der Signalleiter."""
        x, z = s.x, s.z; nx, nz = len(x), len(z)
        tag = np.full((nx, nz), -1, int)        # -1 frei, 0 gnd, 1.. Signal
        names = [n for n in cond if n != 'gnd']
        for k, n in enumerate(['gnd'] + names):
            for lay, a, b in cond.get(n, []):
                iz = s.izF if lay == 'F' else s.izB
                m = (x >= a - 1e-9) & (x <= b + 1e-9)
                if not m.any(): m = np.zeros(len(x), bool); m[int(np.argmin(abs(x - (a + b) / 2)))] = True
                tag[m, iz] = k
        # Dielektrikum je Zelle (Zelle zwischen Knoten)
        zc = (z[:-1] + z[1:]) / 2
        er = np.where((zc > 0) & (zc < s.H), s.eps if eps_on else 1.0, 1.0)     # [nz-1]
        dx = np.diff(x); dz = np.diff(z)
        idx = -np.ones((nx, nz), int); free = tag == -1
        free[0, :] = free[-1, :] = False; free[:, 0] = free[:, -1] = False      # Rand = 0 V (weit weg)
        idx[free] = np.arange(free.sum()); N = free.sum()
        rows, cols, vals = [], [], []
        diag = np.zeros(N)
        # Kopplungen: x-Kanten (i,j)-(i+1,j): Fläche = halbe Zellhöhen oben/unten
        def wx(i, j):
            a = 0.0
            if j > 0: a += er[j - 1] * dz[j - 1] / 2
            if j < nz - 1: a += er[j] * dz[j] / 2
            return a / dx[i]
        def wz(i, j):
            a = 0.0
            if i > 0: a += dx[i - 1] / 2
            if i < nx - 1: a += dx[i] / 2
            return er[j] * a / dz[j]
        edges = []
        I, J = np.meshgrid(np.arange(nx - 1), np.arange(nz), indexing='ij')
        for i, j in zip(I.ravel(), J.ravel()): edges.append((i, j, i + 1, j, wx(i, j)))
        I, J = np.meshgrid(np.arange(nx), np.arange(nz - 1), indexing='ij')
        for i, j in zip(I.ravel(), J.ravel()): edges.append((i, j, i, j + 1, wz(i, j)))
        E = np.array(edges)
        a_i, a_j, b_i, b_j = E[:, 0].astype(int), E[:, 1].astype(int), E[:, 2].astype(int), E[:, 3].astype(int); w = E[:, 4]
        ia, ib = idx[a_i, a_j], idx[b_i, b_j]
        ta, tb = tag[a_i, a_j], tag[b_i, b_j]
        # Matrix
        m = (ia >= 0) & (ib >= 0)
        A = sp.coo_matrix((np.r_[-w[m], -w[m]], (np.r_[ia[m], ib[m]], np.r_[ib[m], ia[m]])), shape=(N, N)).tocsr()
        d = np.zeros(N); np.add.at(d, ia[ia >= 0], w[ia >= 0]); np.add.at(d, ib[ib >= 0], w[ib >= 0])
        A = A + sp.diags(d); lu = spl.splu(A.tocsc())
        nS = len(names); Cm = np.zeros((nS, nS))
        for k in range(nS):
            Vfix = np.zeros((nx, nz)); Vfix[tag == k + 1] = 1.0
            rhs = np.zeros(N)
            mA = (ia >= 0) & (ib < 0); np.add.at(rhs, ia[mA], w[mA] * Vfix[b_i[mA], b_j[mA]])
            mB = (ib >= 0) & (ia < 0); np.add.at(rhs, ib[mB], w[mB] * Vfix[a_i[mB], a_j[mB]])
            V = Vfix.copy(); V[free] = lu.solve(rhs)[idx[free]]
            for l in range(nS):
                # Ladung auf Leiter l: Fluss über alle Kanten mit genau einem Ende auf Leiter l
                ma = (ta == l + 1) & (tb != l + 1); mb = (tb == l + 1) & (ta != l + 1)
                q = np.sum(w[ma] * (V[a_i[ma], a_j[ma]] - V[b_i[ma], b_j[ma]])) + np.sum(w[mb] * (V[b_i[mb], b_j[mb]] - V[a_i[mb], a_j[mb]]))
                Cm[l, k] = q * EPS0          # Längeneinheit mm kürzt sich (Fläche mm / Länge mm)
        return Cm
    def impedances(s, cond):
        C = s.solve(cond, True); Ca = s.solve(cond, False)
        L = np.linalg.inv(Ca) / C0 ** 2
        # Modal (symmetrisch angenähert): odd/even
        Codd = C[0, 0] - C[0, 1]; Ceven = C[0, 0] + C[0, 1]
        Lodd = L[0, 0] - L[0, 1]; Leven = L[0, 0] + L[0, 1]
        Zodd = math.sqrt(Lodd / Codd); Zeven = math.sqrt(Leven / Ceven)
        return dict(Zodd=Zodd, Zeven=Zeven, Zdiff=2 * Zodd, Zcm=Zeven / 2, Zse=math.sqrt(Zodd * Zeven),
                    eeff_odd=C0 ** 2 * Lodd * Codd)

def chain(segs):
    """Segmente (p0,p1) zu einem Pfad verketten (längste Kette)."""
    segs = [tuple(map(tuple, s)) for s in segs]
    used = [False] * len(segs); best = []
    def key(p): return (round(p[0], 3), round(p[1], 3))
    for st in range(len(segs)):
        if used[st]: continue
        path = [segs[st]]; used[st] = True
        for end in (1, 0):
            grow = True
            while grow:
                grow = False; tip = key(path[-1][1]) if end else key(path[0][0])
                for k, sg in enumerate(segs):
                    if used[k]: continue
                    if key(sg[0]) == tip or key(sg[1]) == tip:
                        a, b = (sg if key(sg[0]) == tip else (sg[1], sg[0]))
                        if end: path.append((a, b))
                        else: path.insert(0, (b, a))
                        used[k] = True; grow = True; break
        if sum(math.dist(*p) for p in path) > sum(math.dist(*p) for p in best): best = path
    return best

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('pcb'); ap.add_argument('out')
    ap.add_argument('--cfg', default='km271_usb'); ap.add_argument('--eps', type=float, default=4.5)
    ap.add_argument('--step', type=float, default=0.5); ap.add_argument('--half', type=float, default=5.0)
    a = ap.parse_args(); C = importlib.import_module(a.cfg); os.makedirs(a.out, exist_ok=True)
    G = load_board(a.pcb, C.NETS, C.BRIDGES, C.ALIAS)
    b = parse(open(a.pcb).read())
    segs = {}
    for s in find(b, 'segment'):
        n = C.ALIAS.get(get(s, 'net')[1], get(s, 'net')[1])
        if n in ('DP', 'DM'):
            segs.setdefault((n, get(s, 'layer')[1]), []).append((xy(get(s, 'start')), xy(get(s, 'end'))))
    U = {L: {n: unary_union(p) for n, p in G['sig'][L].items()} for L in ('F.Cu', 'B.Cu')}
    GND = {L: unary_union(G['gnd'][L]) for L in ('F.Cu', 'B.Cu')}
    other = {L: unary_union([p for n, p in U[L].items() if n not in ('DP', 'DM')]) for L in ('F.Cu', 'B.Cu')}
    sec = Section(C.H, a.eps)
    res = []
    for L in ('B.Cu', 'F.Cu'):
        if ('DP', L) not in segs: continue
        path = chain(segs[('DP', L)]); s0 = 0.0
        # Richtung: vom Stecker zum Modul (B.Cu: ab Via unter J2 nach oben, F.Cu: von links nach rechts)
        rev = (path[0][0][1] < path[-1][1][1]) if L == 'B.Cu' else (path[0][0][0] > path[-1][1][0])
        if rev: path = [(b_, a_) for a_, b_ in reversed(path)]
        chainlen = sum(math.dist(*p) for p in path)
        Lo = 'B.Cu' if L == 'F.Cu' else 'F.Cu'
        for p0, p1 in path:
            l = math.dist(p0, p1); t = np.subtract(p1, p0) / max(l, 1e-9); nrm = np.array([-t[1], t[0]])
            for u in np.arange(a.step / 2, l, a.step):
                c = np.add(p0, t * u)
                line = LineString([c - nrm * a.half, c + nrm * a.half])
                def iv(geom, lay):
                    out = []
                    g = line.intersection(geom)
                    for gg in getattr(g, 'geoms', [g]):
                        if gg.is_empty or gg.geom_type != 'LineString': continue
                        q = [np.dot(np.subtract(pt, c), nrm) for pt in gg.coords]
                        out.append((lay, min(q), max(q)))
                    return out
                lf = 'F' if L == 'F.Cu' else 'B'; lb = 'B' if lf == 'F' else 'F'
                cond = {'DP': iv(U[L]['DP'], lf), 'DM': iv(U[L].get('DM', Point(1e9, 1e9).buffer(0.1)), lf),
                        'gnd': iv(GND[L], lf) + iv(GND[Lo], lb)}
                # Leiter, die das Paar nicht berühren (Pads anderer Netze), ignorieren; nur Teile nahe der Achse behalten
                cond['DP'] = [c_ for c_ in cond['DP'] if c_[1] <= 0.05 and c_[2] >= -0.05] or cond['DP'][:1]
                if not cond['DM'] or not cond['DP']: continue
                cond['DM'] = sorted(cond['DM'], key=lambda c_: min(abs(c_[1]), abs(c_[2])))[:1]
                try:
                    z = sec.impedances(cond)
                except Exception as e:
                    print('Fehler', c, e); continue
                gap_dm = min(abs(cond['DM'][0][1]), abs(cond['DM'][0][2])) - 0.1
                ref_below = any(lay == lb and a_ <= 0.1 and b_ >= -0.1 for lay, a_, b_ in cond['gnd'])
                res.append(dict(layer=L, chainlen=chainlen, s=s0 + u, x=c[0], y=c[1], ref=ref_below, gap=gap_dm, **z))
            s0 += l
        print(L, len(res), 'Querschnitte', flush=True)
    pickle.dump(res, open(os.path.join(a.out, 'zline.pkl'), 'wb'))
