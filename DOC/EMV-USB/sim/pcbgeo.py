"""Kupfergeometrie für die Simulation aus einer KiCad-10-.kicad_pcb lesen (ohne KiCad)."""
import re, math
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from shapely.validation import make_valid
from shapely import affinity


def parse(s):
    tok = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+'); st = [[]]
    for m in tok.finditer(s):
        t = m.group()
        if t == '(': st.append([])
        elif t == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(t[1:-1] if t[0] == '"' else t)
    return st[0][0]
def find(n, k): return [c for c in n if isinstance(c, list) and c and c[0] == k]
def get(n, k):
    r = find(n, k); return r[0] if r else None
def xy(n): return [float(v) for v in n[1:3]]

def pad_poly(cx, cy, w, h, rot):
    r = box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    return affinity.rotate(r, -rot, origin=(cx, cy))

def load_board(fn, nets, bridges=None, alias=None):
    """bridges: {lage: [(netz, (x0,y0,x1,y1)), ...]} zusätzliche Kupferflächen (Lötbrücken, 0-Ohm)."""
    alias = alias or {}
    b = parse(open(fn).read())
    out = {'copper': {'F.Cu': [], 'B.Cu': []}, 'vias': [], 'holes': []}
    # Kontur
    for g in find(b, 'gr_poly'):
        if get(g, 'layer')[1] == 'Edge.Cuts':
            out['board'] = Polygon([xy(p) for p in get(g, 'pts') if p[0] == 'xy'])
    for g in find(b, 'gr_rect'):
        if get(g, 'layer')[1] == 'Edge.Cuts':
            (x0, y0), (x1, y1) = xy(get(g, 'start')), xy(get(g, 'end')); out['holes'].append(box(x0, y0, x1, y1))
    gnd = {'F.Cu': [], 'B.Cu': []}; sig = {'F.Cu': {}, 'B.Cu': {}}
    for z in find(b, 'zone'):
        for fp in find(z, 'filled_polygon'):
            # KiCad-Füllungen sind "fractured" (Löcher über Nullbreiten-Schlitze) -> gültig machen
            v = make_valid(Polygon([xy(p) for p in get(fp, 'pts') if p[0] == 'xy']))
            gnd[get(fp, 'layer')[1]] += [q for q in getattr(v, 'geoms', [v]) if q.geom_type == 'Polygon']
    for s in find(b, 'segment'):
        n = get(s, 'net')[1]
        if n in nets:
            ls = LineString([xy(get(s, 'start')), xy(get(s, 'end'))])
            sig[get(s, 'layer')[1]].setdefault(alias.get(n, n), []).append(ls.buffer(float(get(s, 'width')[1]) / 2, quad_segs=4))
    for v in find(b, 'via'):
        n = get(v, 'net')[1]
        if n == 'GND' or n in nets: out['vias'].append((n, tuple(xy(get(v, 'at')))))
    for f in find(b, 'footprint'):
        at = [float(x) for x in get(f, 'at')[1:]]; fx, fy = at[0], at[1]; fr = at[2] if len(at) > 2 else 0
        for p in find(f, 'pad'):
            nn = get(p, 'net'); n = nn[1] if nn else None
            if n != 'GND' and n not in nets: continue
            pa = [float(x) for x in get(p, 'at')[1:]]; px, py = pa[0], pa[1]; pr = pa[2] if len(pa) > 2 else fr
            w, h = [float(x) for x in get(p, 'size')[1:3]]
            th = math.radians(-fr)
            gx = fx + px * math.cos(th) - py * math.sin(th); gy = fy + px * math.sin(th) + py * math.cos(th)
            lays = get(p, 'layers')[1:]
            L = ['F.Cu', 'B.Cu'] if '*.Cu' in lays else [l for l in lays if l in ('F.Cu', 'B.Cu')]
            poly = pad_poly(gx, gy, w, h, pr)
            for l in L:
                if n == 'GND': gnd[l].append(poly)
                else: sig[l].setdefault(alias.get(n, n), []).append(poly)
            if len(L) == 2: out['vias'].append((n, (gx, gy)))
    for l, extra in (bridges or {}).items():
        for n, bx in extra: sig[l].setdefault(n, []).append(box(*bx))
    out['gnd'] = gnd; out['sig'] = sig
    return out
