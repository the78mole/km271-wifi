"""Pruefungen: (1) DC-Streifen gegen R=RS*l/w, (2) HF-Rueckstrom unter Leiterbahn gegen I/(pi d)/(1+(x/d)^2)."""
import numpy as np,time
from shapely.geometry import box
import solver; from solver import *
def D(w,l): return dict(edge=[((0,0),(l,w))],zones=[('G','B',box(0,0,l,w))],tracks=[],vias=[],pads=[])
g=Grid(D(5,50),['G'],.25); inj=np.zeros(g.n); a,b=g.idx[1][:,0],g.idx[1][:,-1]; inj[a]=1/len(a); inj[b]=-1/len(b)
V,I=g.dc(inj,b[0]); print('DC-Streifen: %.4f mOhm, Soll %.4f'%((V[a].mean()-V[b].mean())*1e3,RS*49.75/5*1e3))
g=Grid(D(30,50),['G'],.4); inj=np.zeros(g.n); s=g.nodes([(box(4.5,14.5,5.5,15.5),1)]); e=g.nodes([(box(44.5,14.5,45.5,15.5),1)]); inj[s]=-1/len(s); inj[e]=1/len(e)
As=g.Asrc([((5,15),(45,15),0,.2)]); t=time.time(); I=g.hf(20e6,inj,As); print('it',g.it,'res %.1e'%g.res,'%.0fs'%(time.time()-t))
J=g.J(I)[1][1][:,g.nx//2]; x=g.yc-15; d=DZ*1e3; an=1/(np.pi*d)/(1+(x/d)**2); m=abs(x)<6
print('Summe',J.sum()*g.h); print('x  num  analytisch'); [print('%.1f %.4f %.4f'%(x[i],abs(J[i]),an[i])) for i in np.flatnonzero(m)[::3]]
