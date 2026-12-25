"""KM271-WiFi USB mit Kabel an J2: Netze/Brücken wie km271_usb, dazu Schirmnetz und Kabelgeometrie."""
from km271_usb import NETS as _N, ALIAS as _A, BRIDGES, H, FINE_X, FINE_Y, DZ
NETS = _N + ["Net-(J2-Shield)"]
ALIAS = dict(_A, **{"Net-(J2-Shield)": "SH"})
PLATES = [dict(box=(147.58, 90.13, 165.58, 109.63), gnd=[(147.83, 91.62), (165.33, 91.62), (155.08, 99.34),
                                                          (153.68, 98.64), (156.48, 100.04), (153.68, 100.04), (156.48, 98.64)])]
# Ports: U1 D+/D- gegen Modulplatte, R60 in der Ebene (Pad 1 Schirm 85.24/100.25 -> Pad 2 GND 87.06/100.25)
PORTS = [("U1_D+", "DP", 147.83, 108.13), ("U1_D-", "DM", 147.83, 106.86), ("R60", "R60", 85.24, 100.25)]
# Buchse J2 (Mini-B, Öffnung zur Oberkante y=90): Schirmblech als Kasten über der Buchse
RECEP = (74.0, 92.0, 82.6, 99.6)          # x0, y0, x1, y1
RECEP_Z = 3.9                             # Deckel über F.Cu
SHIELD_PADS = [(73.9, 93.2), (73.9, 98.7), (82.7, 93.2), (82.7, 98.7)]
# Kabel: Rechteckrohr (Schirm) x 75.2-80.6, z 0.8-3.4 über F.Cu, von y=97 bis zum fernen Ende
TUBE_X = (75.2, 80.6); TUBE_Z = (0.8, 3.4); CABLE_Y0 = 97.0
# Innenleiter als Bänder (Drähte ohne Radius wären zu hochohmig und schwingen lange nach):
#  GND-Band x 75.6-80.2 auf 1,2 mm, D+/D- je 1,0 mm breit 0,4 mm darüber (etwa 90 Ohm gegen das GND-Band)
GND_STRIP = (75.6, 80.2, 1.2); SIG_Z = 1.6; STRIP_Y1 = 98.2
WIRES = [("D+", "DP", 78.3, 98.7, (77.4, 78.4)), ("D-", "DM", 79.1, 98.7, (78.8, 79.8)), ("GND", "GND", 76.7, 98.7, None)]
R_FAR = 90.0                              # Host-Abschluss je Leitung gegen Kabelmasse (an das Kabelmodell angepasst)
