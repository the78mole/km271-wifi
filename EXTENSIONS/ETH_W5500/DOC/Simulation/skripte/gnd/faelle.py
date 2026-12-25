"""Rechnet alle Lastfaelle. Aufruf: faelle.py neu.kicad_pcb alt.kicad_pcb aus.pkl [h]"""
import sys,pickle,time,heapq,math,numpy as np
import geo; from solver import *
def pad(d,r,n): return [(p[4],'FB'.index(p[3])) for p in d['pads'] if p[0]==r and p[1]==n]
def pos(d,r,n): return next(p[5] for p in d['pads'] if p[0]==r and p[1]==n)
def grid(d,h,nets=('GND','GNDA')):
    br=[]
    if 'GNDA' in nets: a,b=pos(d,'R2','1'),pos(d,'R2','2'); br=[((*a,0),(*b,0),10e-3,.8e-9)]   # 0-Ohm R2 (0603) ca. 10 mOhm
    return Grid(d,list(nets),h,br)
def inj(g,d,src,snk):
    v=np.zeros(g.n); parts=[]
    for (r,n),w in src.items(): k=g.nodes(pad(d,r,n)); v[k]+=w/len(k); parts.append((k,w))
    k=g.nodes(pad(d,*snk)); v[k]-=sum(src.values())/len(k); return v,k,parts
def path(d,net,A,B):
    """Leiterzug von Pad A nach Pad B als gerichtete Segmente"""
    N=[];E={}
    def nd(p,l):
        for i,(q,m) in enumerate(N):
            if m==l and math.dist(p,q)<.05: return i
        N.append((tuple(p),l)); E[len(N)-1]=[]; return len(N)-1
    for t in d['tracks']:
        if t[0]!=net: continue
        a,b=nd(t[2],'FB'.index(t[1])),nd(t[3],'FB'.index(t[1])); w=math.dist(t[2],t[3]); E[a].append((b,w,t[4]));E[b].append((a,w,t[4]))
    for v in d['vias']:
        if v[0]==net: a,b=nd(v[1:3],0),nd(v[1:3],1); E[a].append((b,.01,None));E[b].append((a,.01,None))
    from shapely.geometry import Point
    n=len(N); pp=[p for p in d['pads'] if p[2]==net]; T={}
    for p in pp:
        l='FB'.index(p[3]); k=nd(p[5],l); T.setdefault((p[0],p[1]),k)
        for i in range(n):
            if N[i][1]==l and i!=k and p[4].distance(Point(N[i][0]))<.01: w=math.dist(N[i][0],p[5]);E[i].append((k,w,.3));E[k].append((i,w,.3))
    D={T[A]:0};P={};h=[(0,T[A])]
    while h:
        c,i=heapq.heappop(h)
        for j,w,b in E[i]:
            if c+w<D.get(j,9e9): D[j]=c+w;P[j]=(i,b);heapq.heappush(h,(c+w,j))
    s=[];j=T[B]
    while j!=T[A]:
        i,b=P[j]
        if b and math.dist(N[i][0],N[j][0])>1e-6: s.append((N[i][0],N[j][0],N[i][1],b))
        j=i
    return s[::-1],D[T[B]]
if __name__=='__main__':
    dn,do=geo.load(sys.argv[1]),geo.load(sys.argv[2]); h=float(sys.argv[4]) if len(sys.argv)>4 else .15; out={'h':h}; teil=sys.argv[5]
    # Aufteilung W5500: Datenblatt nennt nur die Summe (typ. 132 mA). Annahme 30 mA digital (Pin 29), Rest auf die AGND-Pins ueber R2
    AG=['3','9','14','16','19','48']; W={('U3','29'):.030,**{('U3',n):.120/6 for n in AG}}
    def r(tag,d,src,snk,nets=('GND','GNDA')):
        g=grid(d,h,nets) if (tag[0],nets) not in G else G[tag[0],nets]; G[tag[0],nets]=g
        v,k,parts=inj(g,d,src,snk); V,I=g.dc(v,k[0]); V=V-V[k].mean(); cc={kk:g.comp[a[0]] for kk,(a,_) in zip(src,parts)}|{'snk':g.comp[k[0]]}
        if len(set(cc.values()))>1: print('GETRENNT',tag,cc)
        # for a,_ in parts for q in a}|{g.comp[k[0]]})==1
        tot=sum(src.values()); Vs={kk:V[a].mean() for kk,(a,_) in zip(src,parts)}; P=(g.R*I*I).sum()
        iv=I[g.nbx+g.nby:g.m-(1 if 'GNDA' in nets else 0)]; print(tag,nets,'I=%.3f A  Reff=%.2f mOhm'%(tot,P/tot**2*1e3),{k:round(x*1e3,3) for k,x in Vs.items()},'mV; Jmax %.3f A/mm, max Via %.3f A'%(np.nanmax(g.J(I)[0]),abs(iv).max()),flush=True)
        out[tag]=dict(J=g.J(I)[0],V=Vs,R=P/tot**2,I=tot,via=[(*q,i) for q,i in zip(g.via,iv)],ext=(g.x0,g.y0,g.nx,g.ny),cop=None); return g
    G={}
    if teil=='dc':
     r(('neu','w5500'),dn,W,('J1','10')); r(('alt','w5500'),do,W,('J1','10'))
     r(('neu','poe'),dn,{('J1','10'):1.},('J3','8')); r(('neu','poe5v'),dn,{('J3','7'):1.},('J1','1'),('+5V',))
     r(('alt','poe'),do,{('J1','10'):1.},('J3','8'))
    if teil=='hf':
      from shapely.geometry import Polygon
      from shapely.ops import polygonize
      di=dict(dn); bd=max(polygonize([LineString(e) for e in dn['edge']]),key=lambda p:p.area).buffer(-.3)   # Vergleich: B.Cu als geschlossene GND-Flaeche
      di['zones']=[z for z in dn['zones'] if z[1]=='F' and z[0]=='GND']+[('GND','B',bd)]
      for who,d in(('neu',dn),('alt',do),('ideal',di)):
        if len(sys.argv)>6 and who!=sys.argv[6]: continue   # eine Variante je Prozess, bilder.py nimmt mehrere Dateien, durch Komma getrennt
        g=grid(d,h) if who!='ideal' else Grid(d,['GND'],h)
        for net in('SCLK','MOSI','MISO','nCS'):
            u=next(p for p in d['pads'] if p[0]=='U3' and p[2]==net)[1]; jp=next(p for p in d['pads'] if p[0]=='J1' and p[2]==net)[1]
            seg,L=path(d,net,('J1',jp),('U3',u)); v,k,_=inj(g,d,{('U3','29'):1.},('J1','10')); As=g.Asrc(seg); res={}
            # Teilinduktivitaet der Leiterbahn (Neumann, mittl. geom. Abstand 0,2235(w+t))
            P=[];D=[];W=[]
            for p,q,l,w in seg:
                p,q=np.array(p),np.array(q);n=max(1,int(math.dist(p,q)/.05)); P+=[(*(p+(q-p)*(i+.5)/n),l*DZ*1e3) for i in range(n)]; D+=[(q-p)/n]*n; W+=[w]*n
            P=np.array(P);D=np.array(D);ds=((P[:,None]-P[None])**2).sum(-1); Lt=MU/(4*np.pi)*1e-3*((D@D.T)/np.sqrt(ds+(.2235*(np.array(W)+.035))**2)).sum()
            for f in ([1e4,1e5,1e6,20e6] if (net,who)==('SCLK','neu') else [20e6]):
                t=time.time(); I=g.hf(f,v,As); J,_,_=g.J(I); res[f]=J.astype('f4'); Lr=(I.conj()@g.LI(I)).real+2*(As@I).real; res['L',f]=Lt+Lr
                print(who,net,'l=%.1f mm f=%.0e it=%d res=%.0e Ltrace=%.2f Lschleife=%.2f nH'%(L,f,g.it,g.res,Lt*1e9,(Lt+Lr)*1e9),'%.0fs'%(time.time()-t),flush=True)
            out[who,net]=dict(J=res,seg=seg,len=L,ext=(g.x0,g.y0,g.nx,g.ny))
    pickle.dump(out,open(sys.argv[3],'wb'))
