"""Projektangaben KM271-WiFi: USB-Paar J2 -> U3 (TVS) -> JP1/JP2 -> ESP_USB± -> R69/R70 -> U1 (ESP32-S3 IO19/20)."""
NETS = ["Net-(J2-D+)", "Net-(J2-D-)", "Net-(U1-USB_D+)", "Net-(U1-USB_D-)", "ESP_USB+", "ESP_USB-", "Net-(JP1-B)", "Net-(JP2-B)"]
# JP1/JP2 gebrückt 1-2, R69/R70 (2R2) im Feldmodell als Kurzschluss -> ein Leiter je Signal
ALIAS = {"Net-(J2-D+)": "DP", "ESP_USB+": "DP", "Net-(U1-USB_D+)": "DP",
         "Net-(J2-D-)": "DM", "ESP_USB-": "DM", "Net-(U1-USB_D-)": "DM"}
BRIDGES = {"B.Cu": [("DP", (74.8, 91.35, 75.8, 93.65)), ("DM", (80.85, 91.35, 81.85, 93.65))],
           "F.Cu": [("DP", (143.6, 107.4, 145.6, 107.98)), ("DM", (143.6, 105.92, 145.6, 106.5))]}
H = 1.51                      # Kern laut Stackup
FINE_X = [(72, 97), (111, 120), (137, 150)]   # Diagonalen/Mäander/TVS
FINE_Y = [(90, 110.5)]
# Referenzplatten 0,4 mm über F.Cu (PEC), mit GND-Pads verbunden:
#  - Stecker J2: Kontaktträger/Schirm über den Signalpads, Verbindung über J2-Pin 5 (GND)
#  - Modul U1: GND-Lage der ESP32-S3-WROOM-Platine (Schirmbereich), Verbindung über Pin 1, Pin 40, EP
DZ = 0.4
PLATES = [dict(box=(76.45, 98.3, 79.5, 99.1), gnd=[(76.7, 98.7)]),
          dict(box=(147.58, 90.13, 165.58, 109.63), gnd=[(147.83, 91.62), (165.33, 91.62), (155.08, 99.34),
                                                          (153.68, 98.64), (156.48, 100.04), (153.68, 100.04), (156.48, 98.64)])]
# Ports: (Name, Netz, x, y) von F.Cu-Pad hoch zur Referenzplatte
PORTS = [("J2_D+", "DP", 78.3, 98.7), ("J2_D-", "DM", 79.1, 98.7),
         ("U1_D+", "DP", 147.83, 108.13), ("U1_D-", "DM", 147.83, 106.86)]
