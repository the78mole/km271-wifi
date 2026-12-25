"""Luftraum um die Struktur und Prüfgrößen für das Fernfeld (NF2FF).

Die Auswertefläche braucht Abstand zum Kupfer und ein gleichmäßig feines Gitter: Liegt sie nur 3-4 mm neben dem
Leiter oder in einem stark gestuften Gitterbereich, stimmen Fernfeld und Energiebilanz nicht (Testdipol: +35 %).
Mit BOX = 10 mm und 2-mm-Zellen durch die Fläche gehen Portleistung und Strahlungsleistung auf."""
import numpy as np

BOX = 10.0       # Abstand der Auswertefläche zur Struktur (mm)

def extend(lines, margin=60.0, fine=2.0, cmax=15.0, ratio=1.4, npml=8):
    """Gitterlinien der Struktur beidseitig um Luft erweitern: weich auf 'fine', gleichmäßig bis 1,5*BOX,
    dann bis cmax gestuft, zuletzt npml Zellen für die PML (liegen außerhalb von margin)."""
    lines = np.unique(np.asarray(lines, float)); out = list(lines)
    for s, e, d in ((1, lines[-1], lines[-1] - lines[-2]), (-1, lines[0], lines[1] - lines[0])):
        p = e; d = min(d, fine)
        while abs(p - e) < margin:
            d = min(d * ratio, fine if abs(p - e) < 1.5 * BOX else cmax); p += s * d; out.append(p)
        for _ in range(npml): p += s * d; out.append(p)
    return np.unique(np.round(out, 4))

def p_far(theta, phi, Et, Ep, r=1.0):
    """Strahlungsleistung aus dem Fernfeld (Scheitelwerte), theta 0..180, phi 0..<360, in Grad."""
    U = (np.abs(Et) ** 2 + np.abs(Ep) ** 2) / (2 * 376.7303) * r * r
    dt, dp = np.radians(theta[1] - theta[0]), np.radians(phi[1] - phi[0])
    return np.sum(U * np.sin(np.radians(theta))[:, None], axis=(-2, -1)) * dt * dp
