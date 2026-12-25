"""Superposition: aus N Einzel-Port-Läufen (je ein Port angeregt, Rest 50 Ohm) beliebige Beschaltungen nachrechnen.
Generisch: kennt nur Ports, S-Matrix und Fernfeld je Port. Projektspezifisches steht im Auswerteskript."""
import os, pickle, numpy as np

Z0 = 50.0

class MultiPort:
    def __init__(self, rundirs, fmax=None):
        R = [pickle.load(open(os.path.join(d, 'result.pkl'), 'rb')) for d in rundirs]
        R.sort(key=lambda r: r['port'])
        if fmax:                                            # Stützstellen über fmax verwerfen
            m = np.asarray(R[0]['ff_f']) <= fmax
            for r in R:
                for k in ('E_theta', 'E_phi', *(q for q in r if q[:3] in ('aff', 'bff'))): r[k] = r[k][m]
                r['ff_f'] = np.asarray(r['ff_f'])[m]
        self.R = R; N = self.N = len(R)
        self.f = R[0]['ff_f']; nf = len(self.f)
        A = np.zeros((nf, N, N), complex); B = np.zeros_like(A)
        for k, r in enumerate(R):
            for i in range(N):
                A[:, i, k] = r[f'aff{i+1}']; B[:, i, k] = r[f'bff{i+1}']
        Ai = np.linalg.inv(A)
        self.S = B @ Ai                                     # S-Matrix (Z0 = 50 Ohm)
        Et = np.stack([r['E_theta'] for r in R], -1)        # [f, th, ph, k]
        Ep = np.stack([r['E_phi'] for r in R], -1)
        # Feld je Einheits-Einfallswelle an Port j: E_j = sum_k E_run_k * Ai[k, j]
        self.Et = np.einsum('ftpk,fkj->ftpj', Et, Ai)
        self.Ep = np.einsum('ftpk,fkj->ftpj', Ep, Ai)
        self.theta = R[0]['theta']; self.phi = R[0]['phi']
        # Fernfeld-Radius des NF2FF (openEMS: 1 m)
        self.r0 = 1.0

    def solve(self, f_idx, Vs, Zs):
        """Vs, Zs: Thevenin-Quelle je Port (komplex, Länge N) bei Frequenz f_idx -> Einfallswellen a."""
        Zs = np.asarray(Zs, complex); Vs = np.asarray(Vs, complex)
        G = (Zs - Z0) / (Zs + Z0); as_ = Vs * np.sqrt(Z0) / (Zs + Z0)
        S = self.S[f_idx]
        a = np.linalg.solve(np.eye(self.N) - np.diag(G) @ S, as_)
        b = S @ a
        V = np.sqrt(Z0) * (a + b); I = (a - b) / np.sqrt(Z0)
        return a, b, V, I

    def field(self, f_idx, a):
        Et = self.Et[f_idx] @ a; Ep = self.Ep[f_idx] @ a
        return Et, Ep                                        # bei r0 = 1 m

    def transfer(self, Zs, shuntC=None, src_ports=None):
        """Feld (bei 1 m) je 1 V Leerlauf-Quellspannung an jedem Quellport, alle Frequenzen.
        Zs: Funktion f -> Impedanzvektor; shuntC: Kapazität parallel zum Port je Port (F)."""
        N = self.N; nf = len(self.f)
        src_ports = range(N) if src_ports is None else src_ports
        T = {}
        for p in src_ports:
            Tt = np.zeros((nf,) + self.Et.shape[1:3], complex); Tp = np.zeros_like(Tt); Vp = np.zeros((nf, N), complex)
            for fi, f in enumerate(self.f):
                Z = np.asarray(Zs(f), complex); Vs = np.zeros(N, complex); Vs[p] = 1.0
                if shuntC is not None:
                    Yc = 1j * 2 * np.pi * f * np.asarray(shuntC)
                    Zc = np.where(Yc != 0, 1 / np.where(Yc != 0, Yc, 1), np.inf)
                    Zeq = np.where(np.isinf(Zc), Z, Z * Zc / (Z + Zc))
                    Vs = np.where(np.isinf(Zc), Vs, Vs * Zc / (Z + Zc)); Z = Zeq
                a, b, V, I = self.solve(fi, Vs, Z)
                Tt[fi], Tp[fi] = self.field(fi, a); Vp[fi] = V
            T[p] = (Tt, Tp, Vp)
        return T
