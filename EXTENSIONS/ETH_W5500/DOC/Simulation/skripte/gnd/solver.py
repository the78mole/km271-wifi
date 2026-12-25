"""Stromverteilung in zwei Kupferlagen: DC (Flaechenwiderstand) und HF (magneto-quasistatisch).
Gitterzweige in x/y je Lage, Vias als z-Zweige. Teilinduktivitaeten der Zweige per FFT-Faltung."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla, scipy.fft as fft
from shapely.geometry import LineString
from shapely import contains_xy
from shapely.ops import unary_union
MU=4e-7*np.pi; T=35e-6; RS=0.0175e-6/T   # 20 C
DZ=1.545e-3
RVIA=0.0175e-6*1.545e-3/(np.pi*(0.15e-3+10e-6)*20e-6)  # 0,3 mm Bohrung, 20 um Huelse
LVIA=0.7e-9
class Grid:
    def __init__(s,d,nets,h,bridges=(),drop=lambda t:False,win=None):
        s.h=h; e=np.array([p for q in d['edge'] for p in q]) ; x0,y0=e.min(0); x1,y1=e.max(0)
        if win: x0,y0,x1,y1=win
        s.x0,s.y0=x0,y0; s.nx=int(np.ceil((x1-x0)/h)); s.ny=int(np.ceil((y1-y0)/h))
        s.xc=x0+(np.arange(s.nx)+.5)*h; s.yc=y0+(np.arange(s.ny)+.5)*h
        X,Y=np.meshgrid(s.xc,s.yc); s.idx=-np.ones((2,s.ny,s.nx),int); n=0; s.cop={}; s.lab=np.full((2,s.ny,s.nx),-1)
        for li,l in enumerate('FB'):
            for ni,net in enumerate(nets):
                g=unary_union([z[2] for z in d['zones'] if z[0]==net and z[1]==l]+[LineString([t[2],t[3]]).buffer(t[4]/2) for t in d['tracks'] if t[0]==net and t[1]==l and not drop(t)]+[p[4] for p in d['pads'] if p[2]==net and p[3]==l])
                s.cop[net,l]=g
                if g.is_empty: continue
                m=contains_xy(g,X,Y)&(s.lab[li]<0); s.lab[li][m]=ni
                for t in d['tracks']:   # duenne Leiterbahnen luecklos (4-Nachbarschaft) einzeichnen
                    if t[0]!=net or t[1]!=l or drop(t): continue
                    k=max(2,int(np.hypot(t[3][0]-t[2][0],t[3][1]-t[2][1])/h*20)); pv=None
                    for u in np.linspace(0,1,k):
                        i,j=s.ij(t[2][0]+u*(t[3][0]-t[2][0]),t[2][1]+u*(t[3][1]-t[2][1]))
                        for c in ([(i,j)] if pv is None or i==pv[0] or j==pv[1] else [(pv[0],j),(i,j)]):
                            if s.lab[li][c]<0: s.lab[li][c]=ni
                        pv=(i,j)
            m=s.lab[li]>=0; s.idx[li][m]=np.arange(n,n+m.sum()); n+=m.sum()
        s.n=n; I=s.idx; L=s.lab
        s.bx=(I[:,:,:-1]>=0)&(I[:,:,1:]>=0)&(L[:,:,:-1]==L[:,:,1:]); s.by=(I[:,:-1]>=0)&(I[:,1:]>=0)&(L[:,:-1]==L[:,1:])
        a=[I[:,:,:-1][s.bx],I[:,:-1][s.by]]; b=[I[:,:,1:][s.bx],I[:,1:][s.by]]
        s.nbx=len(a[0]); s.nby=len(a[1]); va=[];vb=[];vr=[];vl=[]; s.via=[]
        for v in d['vias']:
            if v[0] not in nets: continue
            i,j=s.ij(v[1],v[2]); p,q=I[0,i,j],I[1,i,j]
            if p>=0 and q>=0: va.append(p);vb.append(q);vr.append(RVIA);vl.append(LVIA);s.via.append((v[1],v[2],v[0]))
        for p in {(q[5],q[2]) for q in d['pads'] if q[6] and q[2] in nets}:
            i,j=s.ij(*p[0]); u,w=I[0,i,j],I[1,i,j]
            if u>=0 and w>=0: va.append(u);vb.append(w);vr.append(RVIA/4);vl.append(LVIA/2);s.via.append((*p[0],p[1]))
        for (p,q,r,l) in bridges: # (x,y,lage),(x,y,lage)
            u=I[p[2]][s.ij(*p[:2])];w=I[q[2]][s.ij(*q[:2])]; assert u>=0 and w>=0; va.append(u);vb.append(w);vr.append(r);vl.append(l)
        s.nv=len(va); a=np.concatenate(a+[np.array(va,int)]); b=np.concatenate(b+[np.array(vb,int)]); m=len(a); s.m=m
        s.A=sp.csr_matrix((np.r_[np.ones(m),-np.ones(m)],(np.r_[a,b],np.r_[np.arange(m)]*1 if False else np.r_[np.arange(m),np.arange(m)])),shape=(n,m)) # +1: Strom verlaesst Knoten a
        s.R=np.r_[np.full(s.nbx+s.nby,RS),vr]; s.Lv=np.array(vl); s.kern()
    def ij(s,x,y): return int((y-s.y0)/s.h),int((x-s.x0)/s.h)
    def kern(s):
        h=s.h*1e-3; ny,nx=2*s.ny,2*s.nx; s.fs=(ny,nx)
        dy=np.minimum(np.arange(ny),ny-np.arange(ny)); dx=np.minimum(np.arange(nx),nx-np.arange(nx)); DX,DY=np.meshgrid(dx,dy); s.K=[]
        g,w=np.polynomial.legendre.leggauss(4); g=g/2; w=w/2
        tri=[(x-y,wx*wy) for x,wx in zip(g,w) for y,wy in zip(g,w)]
        for z in (0,DZ/h):
            r=np.hypot(np.hypot(DX,DY),z); K=1/np.maximum(r,1e-9)
            for i in range(4):
                for j in range(4):
                    if z==0 and i==j==0: v=2.9732
                    elif z==0 and max(i,j)==1:
                        N=24; q=(np.arange(N)+.5)/N; u=np.subtract.outer(q,q).ravel(); c,e=np.histogram(u,np.arange(-N,N+1)/N-.5/N) ; c=c/c.sum(); u=(e[1:]+e[:-1])/2; UX,UY=np.meshgrid(u,u); v=(np.outer(c,c)/np.hypot(UX+j,UY+i).clip(1/N/3)).sum()
                    else: v=sum(w1*w2/np.sqrt((j+u1)**2+(i+u2)**2+z*z) for u1,w1 in tri for u2,w2 in tri)
                    K[(dy==i)[:,None]&(dx==j)[None,:]]=v
            s.K.append(fft.rfft2(K*MU/(4*np.pi)*h,workers=4))
        s.Lself=MU/(4*np.pi)*h*2.9732
    def LI(s,I):
        out=np.empty(s.m,complex); o=0
        for bm in (s.bx,s.by):
            k=bm.sum(); F=np.zeros((2,)+s.fs,complex); f=np.zeros(bm.shape,complex); f[bm]=I[o:o+k]; 
            r=[]
            for part in (f.real,f.imag):
                H=fft.rfft2(part,s.fs,workers=4); G=np.stack([H[0]*s.K[0]+H[1]*s.K[1],H[0]*s.K[1]+H[1]*s.K[0]]); r.append(fft.irfft2(G,s.fs,workers=4)[:,:bm.shape[1],:bm.shape[2]])
            out[o:o+k]=(r[0]+1j*r[1])[bm]; o+=k
        out[o:]=s.Lv*I[o:]; return out
    def Asrc(s,segs):
        """Flussverkettung der Zweige durch 1 A in Segmenten [(p,q,lage,breite)] (mm)"""
        out=np.zeros(s.m); h=s.h; pts=[];
        for p,q,l,w in segs:
            p,q=np.array(p,float),np.array(q,float); D=np.hypot(*(q-p)); k=max(1,int(np.ceil(D/.1)));
            for t in (np.arange(k)+.5)/k: pts.append((*(p+(q-p)*t),l,*((q-p)/k),w))
        for ax,(bm,ox,oy) in enumerate(((s.bx,1.,.5),(s.by,.5,1.))):
            li,iy,ix=np.nonzero(bm); x=s.x0+(ix+ox)*h; y=s.y0+(iy+oy)*h; r=np.zeros(len(x))
            for P in pts:
                r+=P[3+ax]/np.sqrt((x-P[0])**2+(y-P[1])**2+((li!=P[2])*DZ*1e3)**2+(.2235*(P[5]+h))**2)
            o=0 if ax==0 else s.nbx; out[o:o+len(x)]=r*MU/(4*np.pi)*h*1e-3
        return out
    def nodes(s,geoms):
        """[(geom,lage)] -> Knotenliste"""
        X,Y=np.meshgrid(s.xc,s.yc); r=[]
        for g,l in geoms:
            m=contains_xy(g,X,Y)&(s.idx[l]>=0); r.append(s.idx[l][m])
        r=np.concatenate(r); assert len(r); return r
    def dc(s,inj,ref):
        G=sp.diags(1/s.R); Y=(s.A@G@s.A.T).tocsc(); keep=np.ones(s.n,bool)
        nc,lb=sp.csgraph.connected_components(Y,directed=False); 
        fix={c:np.flatnonzero(lb==c)[0] for c in range(nc)}; fix[lb[ref]]=ref; keep[list(fix.values())]=False
        V=np.zeros(s.n); 
        if not hasattr(s,'_lu') or s._lu[0]!=ref: s._lu=(ref,sla.splu(Y[keep][:,keep]))
        V[keep]=s._lu[1].solve(inj[keep]); s.comp=lb; return V,s.A.T@V/s.R
    def hf(s,f,inj,Asrc,tol=1e-4,Isrc=1.,maxit=400):
        w=2*np.pi*f; rs=max(1,T/np.sqrt(0.0175e-6/(np.pi*f*MU))) 
        R=s.R*rs; Z=R+1j*w*np.r_[np.full(s.nbx+s.nby,s.Lself*2.2),s.Lv]
        Y=(s.A@sp.diags(1/Z)@s.A.T).tocsc(); nc,lb=sp.csgraph.connected_components(Y,directed=False); keep=np.ones(s.n,bool); keep[[np.flatnonzero(lb==c)[0] for c in range(nc)]]=False
        lu=sla.splu(Y[keep][:,keep]); A=s.A[keep]; m=s.m; nk=keep.sum(); sc=1/abs(Z[0])
        # Gleichungen: Z I - A^T V = -jw Asrc ; A I = inj   (inj: Einspeisung in Knoten)
        def prec(r):
            a,b=r[:m]/sc,r[m:]; t=a/Z; V=lu.solve(b-A@t); return np.r_[t+(A.T@V)/Z,V]
        def op(x):
            I,V=x[:m],x[m:]; return np.r_[(R*I+1j*w*s.LI(I)-A.T@V)*sc,A@I]
        b=np.r_[-1j*w*Asrc*sc,inj[keep]].astype(complex); it=[0]
        x,info=sla.gmres(sla.LinearOperator((m+nk,m+nk),op,dtype=complex),b,M=sla.LinearOperator((m+nk,m+nk),prec,dtype=complex),rtol=tol,restart=120,maxiter=maxit//120+1,callback=lambda r:it.__setitem__(0,it[0]+1),callback_type='pr_norm')
        I=x[:m]; s.res=np.linalg.norm(op(x)-b)/np.linalg.norm(b); s.it=it[0]; return I
    def J(s,I):
        """Betrag der Flaechenstromdichte je Zelle in A/mm"""
        jx=np.zeros((2,s.ny,s.nx),I.dtype); jy=jx.copy(); bx=np.zeros(s.bx.shape,I.dtype); by=np.zeros(s.by.shape,I.dtype); bx[s.bx]=I[:s.nbx]; by[s.by]=I[s.nbx:s.nbx+s.nby]
        jx[:,:,:-1]+=bx/2; jx[:,:,1:]+=bx/2; jy[:,:-1]+=by/2; jy[:,1:]+=by/2
        j=np.sqrt(abs(jx)**2+abs(jy)**2)/s.h; return np.where(s.idx>=0,j,np.nan),jx/s.h,jy/s.h
