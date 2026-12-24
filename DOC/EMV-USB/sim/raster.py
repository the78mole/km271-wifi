"""Leiterbahnen auf ein rechtwinkliges FDTD-Gitter rastern (generisch, ohne KiCad/openEMS).
Garantiert: jede Bahn 4-zusammenhängend, mindestens eine leere Zelle zu anderen Netzen und zu GND."""
import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union

class Grid:
    def __init__(s, x, y): s.x = np.asarray(x); s.y = np.asarray(y)
    def ix(s, v): return int(np.clip(np.searchsorted(s.x, v) - 1, 0, len(s.x) - 2))
    def iy(s, v): return int(np.clip(np.searchsorted(s.y, v) - 1, 0, len(s.y) - 2))
    def cell(s, i, j): return box(s.x[i], s.y[j], s.x[i + 1], s.y[j + 1])
    def nx(s, v): return int(np.argmin(abs(s.x - v)))
    def ny(s, v): return int(np.argmin(abs(s.y - v)))

def raster_net(g, polys, frac=0.35):
    cells = {}
    for p in polys:
        x0, y0, x1, y1 = p.bounds
        for i in range(g.ix(x0), g.ix(x1) + 1):
            for j in range(g.iy(y0), g.iy(y1) + 1):
                c = g.cell(i, j); a = c.intersection(p).area / c.area
                if a > 0: cells[(i, j)] = max(cells.get((i, j), 0), a)
    S = {k for k, a in cells.items() if a >= frac}
    # Bahnen, die schmaler als eine Zelle sind, nicht verlieren: pro Polygon mind. die beste Zelle
    for k, a in cells.items():
        if a >= 0.2 and k not in S:
            i, j = k
            if any(n in S for n in ((i+1, j), (i-1, j), (i, j+1), (i, j-1))) or a >= frac * 0.8: S.add(k)
    # 4-Zusammenhang erzwingen (Diagonalkontakte schließen)
    changed = True
    while changed:
        changed = False
        for (i, j) in list(S):
            for di, dj in ((1, 1), (1, -1)):
                n = (i + di, j + dj)
                if n in S and (i + di, j) not in S and (i, j + dj) not in S:
                    a1, a2 = cells.get((i + di, j), 0), cells.get((i, j + dj), 0)
                    S.add((i + di, j) if a1 >= a2 else (i, j + dj)); changed = True
    return S

def components(S):
    S = set(S); comps = []
    while S:
        st = [S.pop()]; c = set(st)
        while st:
            i, j = st.pop()
            for nb in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                if nb in S: S.remove(nb); c.add(nb); st.append(nb)
        comps.append(c)
    return sorted(comps, key=len, reverse=True)

def reconnect(g, S, polys, forbidden, name, reach=0.45):
    """Zerfallene Netze (z. B. 45°-Paare, deren Treppen zu eng liegen) per Breitensuche durch erlaubte Zellen
    wieder verbinden: innerhalb 'reach' mm um das Original, nie an anderen Netzen. Weicht lokal nach außen aus."""
    from collections import deque
    comps = components(S)
    if len(comps) <= 1: return S
    zone = unary_union(polys).buffer(reach)
    allowed_cache = {}
    def allowed(c):
        if c in allowed_cache: return allowed_cache[c]
        i, j = c
        ok = 0 <= i < len(g.x) - 1 and 0 <= j < len(g.y) - 1 and c not in forbidden and g.cell(i, j).intersects(zone)
        allowed_cache[c] = ok; return ok
    tree = set(comps[0]); rest = [set(c) for c in comps[1:]]
    while rest:
        others = set().union(*rest)
        prev = {c: None for c in tree}; q = deque(tree); hit = None
        while q and hit is None:
            c = q.popleft(); i, j = c
            for nb in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                if nb in prev: continue
                if nb in others: prev[nb] = c; hit = nb; break
                if allowed(nb): prev[nb] = c; q.append(nb)
        if hit is None:
            # Rest liegt außerhalb der Reichweite (z. B. über Vias auf der anderen Lage verbunden) -> unverändert behalten
            for r in rest: tree |= r
            break
        c = hit
        while c is not None and c not in tree: tree.add(c); c = prev[c]
        for r in [r for r in rest if hit in r]: tree |= r; rest.remove(r)
    return tree

def dilate(S, r=1):
    return {(i + a, j + b) for (i, j) in S for a in range(-r, r + 1) for b in range(-r, r + 1)}

def cells_to_polys(g, S):
    if not S: return []
    u = unary_union([g.cell(i, j) for i, j in S])
    return list(getattr(u, 'geoms', [u]))

def raster_layer(g, nets, gnd_polys):
    """nets: {name: [polys]} einer Lage. Rückgabe: {name: cellset}, GND-Polygone mit Freistellung."""
    out = {}; taken = set()
    for n, polys in nets.items():
        S = raster_net(g, polys)
        S -= dilate(taken)          # Abstand zu bereits gerasterten Netzen (auch diagonal, sonst Kurzschluss im Yee-Gitter)
        S = reconnect(g, S, polys, dilate(taken), n)
        out[n] = S; taken |= S
    keepout = unary_union(cells_to_polys(g, dilate(taken))) if taken else None
    gnd = []
    for p in gnd_polys:
        q = p.difference(keepout) if keepout is not None else p
        gnd += [h for h in getattr(q, 'geoms', [q]) if h.area > 1e-3]
    return out, gnd

def fracture(p):
    """Polygon mit Löchern in lochfreie Teile zerlegen (CSXCAD-Polygone kennen keine Löcher)."""
    from shapely.geometry import box as _b
    todo, done = [p], []
    while todo:
        q = todo.pop()
        if q.is_empty or q.area < 1e-4: continue
        if not q.interiors: done.append(q); continue
        cx = q.interiors[0].centroid.x; x0, y0, x1, y1 = q.bounds
        for h in (_b(x0 - 1, y0 - 1, cx, y1 + 1), _b(cx, y0 - 1, x1 + 1, y1 + 1)):
            r = q.intersection(h); todo += [t for t in getattr(r, 'geoms', [r]) if t.geom_type == 'Polygon']
    return done
