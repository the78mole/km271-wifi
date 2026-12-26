"""Heatmaps. Aufruf: bilder.py neu alt dc.pkl hf.pkl[,hf2.pkl...] zielordner"""
import sys,pickle,numpy as np,matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt; from matplotlib.colors import LogNorm; from matplotlib.patches import Polygon as MP
import geo; from shapely.ops import unary_union
from shapely.geometry import LineString
dn,do=geo.load(sys.argv[1]),geo.load(sys.argv[2]); D=pickle.load(open(sys.argv[3],'rb')); H={k:v for f in sys.argv[4].split(',') for k,v in pickle.load(open(f,'rb')).items()}; Z=sys.argv[5]
plt.rcParams.update({'font.size':8,'axes.titlesize':9,'font.family':'DejaVu Sans'})
cm=plt.get_cmap('inferno').copy(); cm.set_bad((0,0,0,0))
def draw(ax,d,J,li,ext,norm,refs,h,win=None,seg=None,other=('GND','GNDA')):
    x0,y0,nx,ny=ext; ax.set_facecolor('#e4e7ea')
    l='FB'[li]
    for t in d['tracks']:
        if t[1]==l and t[0] not in other: ax.plot([t[2][0],t[3][0]],[t[2][1],t[3][1]],color='#7f9db5',lw=t[4]*SC,solid_capstyle='round',zorder=1)
    for p in d['pads']:
        if p[3]==l and p[2] not in other: ax.fill(*p[4].exterior.xy,color='#b9c4cd',zorder=1.1)
    im=ax.imshow(J[li],extent=(x0,x0+nx*h,y0+ny*h,y0),origin='upper',norm=norm,cmap=cm,interpolation='nearest',zorder=2)
    for e in d['edge']: ax.plot(*zip(*e),color='#222',lw=1,zorder=4)
    for v in d['vias']:
        if v[0] in other: ax.plot(v[1],v[2],'o',ms=1.6,mfc='none',mec='#5fd3e8',mew=.5,zorder=3)
    if seg:
        for p,q,sl,w in seg: ax.plot([p[0],q[0]],[p[1],q[1]],color='#38f06a',lw=1.6,ls='-' if sl==li else (0,(2,1.5)),zorder=5)
    for r,(x,y,t) in refs.items(): ax.text(x,y,r if not t else t,color='white',fontsize=7,ha='center',va='center',zorder=6,bbox=dict(fc='#00000099',ec='none',pad=1))
    x1,y1=x0+nx*h,y0+ny*h; w=win or (x0,y0,x1,y1); ax.set_xlim(w[0]-.6,w[2]+.6); ax.set_ylim(w[3]+.6,w[1]-.6); ax.set_aspect('equal'); ax.tick_params(labelsize=6); return im
SC=2.6; R=lambda d,*n:{k:(d['refs'][k][0],d['refs'][k][1],None) for k in n}
def cb(f,im,ax,t): c=f.colorbar(im,ax=ax,shrink=.85,pad=.015); c.set_label(t)
def two(rows,fn,title,norm,label,win=None,size=None):
    f,a=plt.subplots(len(rows),2,figsize=size or (12.5,3.9*len(rows)),squeeze=False,layout='constrained')
    for r,(d,J,ext,nm,refs,seg,oth) in enumerate(rows):
        for li in(0,1): im=draw(a[r][li],d,J,li,ext,norm,refs,h,win,seg,oth); a[r][li].set_title(nm+(', Oberseite (F.Cu)' if li==0 else ', Unterseite (B.Cu), Durchsicht von oben'))
    f.suptitle(title,fontsize=11); cb(f,im,a,label); f.savefig(f'{Z}/{fn}.png',dpi=170); plt.close(f)
G=('GND','GNDA'); h=D['h']; rn=R(dn,'U3','R2','J1','TR1','J3'); ro=R(do,'U3','R2','J1','TR1','J3')
w=lambda *k:D[k]
two([(dn,w('neu','w5500')['J'],w('neu','w5500')['ext'],'Neues Layout',rn,None,G),(do,w('alt','w5500')['J'],w('alt','w5500')['ext'],'v0.1.0',ro,None,G)],'1_dc_w5500','Gleichstrom des W5500 (150 mA) zurück zu J1 Pin 10',LogNorm(1e-3,.3),'Stromdichte in A/mm Breite')
two([(dn,w('neu','poe')['J'],w('neu','poe')['ext'],'GND, neu',rn,None,G),(do,w('alt','poe')['J'],w('alt','poe')['ext'],'GND, v0.1.0',ro,None,G),(dn,w('neu','poe5v')['J'],w('neu','poe5v')['ext'],'+5 V, neu',rn,None,('+5V',))],'2_dc_poe','PoE-Speisung mit 1 A zwischen J3 und J1',LogNorm(1e-2,2),'Stromdichte in A/mm Breite')
h=H['h']; W=(136.6,88,166,111); N=LogNorm(3e-3,.5); s=H['neu','SCLK']
f,a=plt.subplots(2,4,figsize=(17,6.6),layout='constrained')
for c,(fr,n) in enumerate(((1e4,'10 kHz'),(1e5,'100 kHz'),(1e6,'1 MHz'),(20e6,'20 MHz'))):
    for li in(0,1): im=draw(a[li][c],dn,s['J'][fr],li,s['ext'],N,R(dn,'U3','J1'),h,W,s['seg']); a[li][c].set_title(f'{n}, '+('Oberseite' if li==0 else 'Unterseite'))
f.suptitle('Rückstrom von SCLK (1 A) in der GND-Fläche, abhängig von der Frequenz. Grün: SCLK, gestrichelt auf der anderen Lage',fontsize=11); cb(f,im,a,'Stromdichte in A/mm je 1 A Signalstrom'); f.savefig(f'{Z}/3_hf_sclk_frequenz.png',dpi=160); plt.close(f)
f,a=plt.subplots(3,4,figsize=(17,9.6),layout='constrained')
for c,n in enumerate(('SCLK','MOSI','MISO','nCS')):
    s=H['neu',n]
    for li in(0,1): im=draw(a[li][c],dn,s['J'][20e6],li,s['ext'],N,R(dn,'U3','J1'),h,W,s['seg']); a[li][c].set_title(f'{n}, aktuell, '+('Oberseite' if li==0 else 'Unterseite')+(f"  (Schleife {s['J']['L',20e6]*1e9:.1f} nH)" if li==0 else ''))
    s=H['alt',n]; im=draw(a[2][c],do,s['J'][20e6],1,s['ext'],N,R(do,'U3','J1'),h,W,s['seg']); a[2][c].set_title(f"{n}, v0.1.0, Unterseite  (Schleife {s['J']['L',20e6]*1e9:.1f} nH)")
f.suptitle('Rückstrom der SPI-Leitungen bei 20 MHz (je 1 A). Grün: Signalleitung, gestrichelt auf der anderen Lage',fontsize=11); cb(f,im,a,'Stromdichte in A/mm je 1 A Signalstrom'); f.savefig(f'{Z}/4_hf_spi_20MHz.png',dpi=160)
plt.close(f)
if len(sys.argv)>6:
    Wk=pickle.load(open(sys.argv[6],'rb')); h=.2; vs,ts=Wk['V']; e=dict(dn,vias=dn['vias']+vs)
    f,a=plt.subplots(2,3,figsize=(15.5,7.6),layout='constrained')
    for r,nm in enumerate(('heute','A+B')):
        for c,(k,li,nn,t) in enumerate((('SCLK',0,N,'SCLK 20 MHz, Oberseite'),('SCLK',1,N,'SCLK 20 MHz, Unterseite'),('poe',0,LogNorm(1e-2,2),'PoE 1 A, Oberseite'))):
            im=draw(a[r][c],e if r else dn,Wk[nm,k],li,Wk['ext'],nn,R(dn,'U3','J1','C33'),h,W if c<2 else (136.6,76.3,166,111),H['neu','SCLK']['seg'] if c<2 else None); a[r][c].set_title(('Heute: ' if r==0 else 'Mit Vorschlag A und B: ')+t)
            if r==1:
                for v in vs: a[r][c].plot(v[1],v[2],'o',ms=7,mfc='none',mec='#00e5ff',mew=1.6,zorder=7)
            f.colorbar(im,ax=a[r][c],shrink=.8,label='A/mm')
    f.suptitle('Wirkung der zusätzlichen GND-Vias (türkise Kreise) und der Brücke neben C33',fontsize=11); f.savefig(f'{Z}/5_vorschlag.png',dpi=160)
