"""Liest Kupfer direkt aus einer .kicad_pcb (ohne KiCad)."""
import re,math
from shapely.geometry import Polygon,LineString,Point,box
from shapely import affinity
def fl(k,b):
    m=re.search(r'\(%s ([-\d. ]+)\)'%k,b); return [float(x) for x in m[1].split()] if m else None
def load(fn):
    s=open(fn).read(); d=dict(zones=[],tracks=[],vias=[],pads=[],edge=[],refs={})
    nm=dict(re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',s))
    def net(b):
        m=re.search(r'\(net (?:(\d+) ?)?(?:"([^"]*)")?\)',b)
        return '' if not m else (m[2] if m[2] is not None else nm.get(m[1],''))
    top=lambda k:re.findall(r'\n\t\(%s\n.*?\n\t\)'%k,s,re.S)
    for z in top('zone'):
        n=re.search(r'\(net_name "([^"]*)"',z); n=n[1] if n else net(z)
        for f in re.findall(r'\(filled_polygon.*?\n\t\t\)',z,re.S):
            p=Polygon([(float(a),float(b)) for a,b in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)',f)]).buffer(0)
            d['zones'].append((n,re.search(r'layer "([FB])',f)[1],p))
    for t in top('segment'): d['tracks'].append((net(t),re.search(r'layer "([FB])',t)[1],fl('start',t),fl('end',t),fl('width',t)[0]))
    for v in top('via'): d['vias'].append((net(v),*fl('at',v)[:2],fl('size',v)[0],fl('drill',v)[0]))
    for e in top('gr_line'):
        if 'Edge.Cuts' in e: d['edge'].append((fl('start',e),fl('end',e)))
    for F in re.findall(r'\n\t\(footprint .*?\n\t\)',s,re.S):
        o=fl('at',F); a=o[2] if len(o)>2 else 0; th=math.radians(a); ref=re.search(r'"Reference" "([^"]+)"',F)[1]; d['refs'][ref]=o
        for p in re.findall(r'\n\t\t\(pad .*?\n\t\t\)',F,re.S):
            q=fl('at',p); w=fl('size',p); lay=re.search(r'\(layers ([^)]*)\)',p)[1]
            x=o[0]+q[0]*math.cos(th)+q[1]*math.sin(th); y=o[1]-q[0]*math.sin(th)+q[1]*math.cos(th)
            g=affinity.translate(affinity.rotate(box(-w[0]/2,-w[1]/2,w[0]/2,w[1]/2),-(q[2] if len(q)>2 else 0)),x,y)
            for l in 'FB':
                if f'"{l}.Cu"' in lay or '"*.Cu"' in lay: d['pads'].append((ref,re.search(r'pad "([^"]*)"',p)[1],net(p),l,g,(x,y),'thru_hole' in p[:60]))
    return d
if __name__=='__main__':
    import sys; d=load(sys.argv[1]); print({k:len(v) for k,v in d.items()})
    for z in d['zones']: print('zone',z[0],z[1],round(z[2].area,1),[round(v,1) for v in z[2].bounds])
    for p in d['pads']:
        if p[0] in('J1','J3') or p[0] in('U3','R2') and p[2] in('GND','GNDA'): print(p[0],p[1],p[2],p[3],[round(v,2) for v in p[5]],round(p[4].area,2))
    for t in d['tracks']:
        if t[0] in('GND','+5V'): print(t)
