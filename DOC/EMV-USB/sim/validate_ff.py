"""Validierung der Fernfeldrechnung: verlustfreier 1,1-m-Leiter, außermittig gespeist (wie Kabel + Platine).
Abgestrahlte Leistung aus dem Fernfeld muss gleich der am Port aufgenommenen Leistung sein. validate_ff.py <outdir>"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from CSXCAD import ContinuousStructure
from openEMS import openEMS
from airmesh import extend, p_far, BOX
o = os.path.abspath(sys.argv[1])
F = openEMS(NrTS=100000, EndCriteria=1e-6); F.SetGaussExcite(0.5e9, 0.5e9); F.SetBoundaryCond(['PML_8'] * 6)
C = ContinuousStructure(); F.SetCSX(C); m = C.GetGrid(); m.SetDeltaUnit(1e-3); pec = C.AddMetal('cu')
q = np.arange(-4, 4.1, 2)
m.AddLine('x', extend(q)); m.AddLine('z', extend(q))
m.AddLine('y', extend(np.r_[np.arange(-1000, -9, 5), np.arange(-8, 9, 2), np.arange(10, 101, 5)]))
pec.AddBox([-2, -1000, 0], [2, -2, 0], priority=10); pec.AddBox([-2, 2, 0], [2, 100, 0], priority=10)
p = F.AddLumpedPort(1, 50, [-2, -2, 0], [2, 2, 0], 'y', excite=1.0)
f = np.array([30, 42, 60, 90, 132, 200, 300, 600, 900.]) * 1e6
nf = F.CreateNF2FFBox(start=[-4 - BOX, -1000 - BOX, -BOX], stop=[4 + BOX, 100 + BOX, BOX], frequency=f)
F.Run(o, verbose=0, cleanup=True); p.CalcPort(o, f, ref_impedance=50)
t = np.arange(0, 181, 3.); ph = np.arange(0, 360, 3.)
r = nf.CalcNF2FF(o, f, t, ph, center=[0, -450, 0], read_cached=False)
P = p_far(t, ph, np.array(r.E_theta), np.array(r.E_phi))
print('f/MHz     ', (f / 1e6).tolist()); print('Pfar/Pacc ', np.round(P / p.P_acc, 3).tolist())
print('Prad/Pacc ', np.round(np.array(r.Prad) / p.P_acc, 3).tolist()); print('Rin/Ohm   ', np.round((p.uf_tot / p.if_tot).real, 1).tolist())
