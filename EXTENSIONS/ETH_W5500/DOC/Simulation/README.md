# Simulationen zur W5500-Extension

Stand des Layouts: Commit `4a6550f` (25.12.2026, geschirmte RJ45-Buchse), Vergleich mit `w5500/v0.1.0`. Alles hier ist gerechnet, nicht gemessen.

| Thema | Ergebnis |
|---|---|
| [Versorgung](#1-versorgung-aus-dem-hauptboard) | Der W5500 bekommt mindestens 3,29 V, solange der Innenwiderstand der Buderus-5-V höchstens 1,5 Ω beträgt |
| [Quarz](#2-quarz) | ±41 ppm im ungünstigsten Fall, erlaubt sind ±50 ppm |
| [Ethernet-Abschluss](#3-ethernet-abschluss) | Rückflussdämpfung mindestens 17,5 dB von 2 bis 80 MHz, über der Grenze der Norm |
| [Gleichtakt und Stoß](#4-gleichtakt-und-stoßspannung) | Die Kondensatoren haben bei 2,1 kV Spitze ausreichend Reserve |
| [Strom in der GND-Fläche](#5-stromverteilung-in-der-gnd-fläche) | Gleichstrom und PoE sind unkritisch, die SPI-Rückströme liegen auf dem Stand von v0.1.0 |

## 1. Versorgung aus dem Hauptboard

![Versorgung](1_versorgung.png)

Seit v0.2.0 kommen die +3,3 V immer vom Schaltregler des Hauptboards. Simuliert ist ein Lastsprung des ESP32-S3 von 60 auf 460 mA, der W5500 zieht dabei 150 mA.

- Bis 1,5 Ω Innenwiderstand der Buderus-5-V bleibt die Spannung am W5500 bei 3,29 V.
- Ab etwa 2,2 Ω fällt sie während des Lastsprungs unter 2,97 V, die Untergrenze des W5500. Das betrifft den ESP32 genauso. Der tatsächliche Innenwiderstand ist nur geschätzt.

## 2. Quarz

![Quarz](2_quarz.png)

Y1 (C9006, 12 pF Lastkapazität) mit C7 = C8 = 15 pF. Bei 4 pF Streukapazität beträgt die Summe aus Lastfehlanpassung, Toleranz, Temperatur und Alterung 41 ppm. C0 und C1 des Quarzes sind typische Werte der Bauform, keine Datenblattwerte.

## 3. Ethernet-Abschluss

![Ethernet-Abschluss](3_ethernet_abschluss.png)

- RX: 105 Ω bei 10 MHz, Rückflussdämpfung mindestens 17,5 dB zwischen 2 und 80 MHz. Ohne R18/R19 wären es nur 12 dB.
- TX: 100 Ω bei 10 MHz, mindestens 17,7 dB.
- R4 = 12,4 kΩ trifft die Mitte des erlaubten Pegelfensters.
- Die TVS D11 ist mit 0,5 pF je Leitung enthalten. Der Übertrager ist ein Ersatzmodell mit angenommener Streuinduktivität.

## 4. Gleichtakt und Stoßspannung

![Gleichtakt](4_gleichtakt.png)

- Die Leitungsseite und der Schirm der Buchse sind nur über C33 (1 nF/3 kV) mit GND verbunden. Zwischen 10 und 200 MHz bleibt der Weg unter 40 Ω. Darüber begrenzt die Induktivität der Leitung, angenommen sind 30 nH.
- Stoß mit 2,1 kV Spitze (Scheitelwert von 1500 V AC): an C33 1,95 kV, an den 4,7-nF-Kondensatoren 103 V.
- Das ist eine Aussage über die Kondensatoren. Die Isolationsfestigkeit der Buchse muss ein Hochspannungstest zeigen, ihr Datenblatt nennt nur 1000 V AC oder 1500 V DC.

## 5. Stromverteilung in der GND-Fläche

### Gleichstrom des W5500

![Gleichstrom W5500](5_gnd_dc_w5500.png)

| | v0.1.0 | v0.2.0 |
|---|---|---|
| GND-Pin U3.29 gegen J1.10 | 0,77 mV | 0,84 mV |
| schlechtester AGND-Pin (U3.48) gegen J1.10 | 2,71 mV | 2,78 mV |
| höchster Strom in einem Via | 40 mA | 47 mA |

Angenommen sind 150 mA: 30 mA über Pin 29 und 120 mA gleichmäßig über die GNDA-Pins und R2. Das Datenblatt nennt keine Aufteilung.

### PoE-Speisung mit 1 A

> Bild und Tabelle zeigen den Stand vor dem Umbau vom 25.12.2026. Seitdem laufen die +5 V an der unteren Kante und J3 ist um 180° gedreht. Neu gerechnet (Raster 0,15 mm): GND 11,1 mΩ, +5 V 38 mΩ (1,0 mm breit).

![PoE](6_gnd_poe.png)

| | v0.1.0 | v0.2.0 |
|---|---|---|
| GND J3 bis J1 | 7,6 mΩ | 31,5 mΩ |
| +5 V J3 bis J1 | nicht verglichen | 47,4 mΩ |
| höchster Strom in einem GND-Via | 0,43 A | 0,44 A |

Hin- und Rückweg zusammen verlieren 79 mV bei 1 A. Der höhere GND-Widerstand kommt von der 0,7 mm breiten GND-Leitung neben der +5-V-Leitung. Sie ist nötig, weil GND unter der Buchse wegen der Isolation nicht durchgehen darf. Die +5 V wechseln neben J3 über ein einzelnes Via die Lage, dort fließt der volle Strom.

### Rückstrom der SPI-Leitungen

![SCLK über der Frequenz](7_gnd_sclk_frequenz.png)

![SPI bei 20 MHz](8_gnd_spi_20MHz.png)

Schleifeninduktivität bei 20 MHz. „Ideal“ ist dasselbe Layout mit geschlossener GND-Fläche auf der Unterseite:

| Leitung | ideal | v0.1.0 | v0.2.0 |
|---|---|---|---|
| SCLK | 15,8 nH | 25,0 nH | 25,4 nH |
| MOSI | 18,7 nH | 23,1 nH | 23,5 nH |
| MISO | 18,2 nH | 22,6 nH | 22,9 nH |
| nCS | 16,8 nH | 22,0 nH | 22,5 nH |

Die +3,3-V-Leitung auf der Unterseite unterbricht die GND-Fläche zwischen J1 und W5500, deshalb bleibt der Abstand zum Idealwert. Schaltet eine Leitung 8 mA in 3 ns (Annahme), entstehen an den rund 10 nH über dem Idealwert bei SCLK etwa 26 mV im GND. Für die Logikpegel ist das unkritisch.

### Modell

- Kupfer 35 µm, Lagenabstand 1,545 mm, 20 °C, Vias 0,3 mm mit 20 µm Hülse, R2 mit 10 mΩ angenommen. Raster 0,1 mm.
- Gerechnet sind GND und GNDA samt Vias. Ströme in anderen Netzen wie +3,3 V fehlen.
- HF: magneto-quasistatisches Teilinduktivitäts-Modell. Der Rückstrom ist auf 1 A normiert, er tritt an U3 Pin 29 ein und an J1 Pin 10 aus.
- Der Rechenkern wurde an einem Kupferstreifen (Abweichung unter 0,1 %) und am Rückstrom unter einer Leiterbahn (1 bis 3 % nahe der Leitung) geprüft.

## Skripte

`skripte/s1_power.py` bis `s4_cm.py` brauchen Python mit numpy und matplotlib, alle außer `s2_xtal.py` auch ngspice. `skripte/gnd/` liest die `.kicad_pcb` direkt und braucht zusätzlich scipy und shapely:

```bash
python3 faelle.py neu.kicad_pcb alt.kicad_pcb dc.pkl 0.1 dc
python3 faelle.py neu.kicad_pcb alt.kicad_pcb hf.pkl 0.1 hf
python3 bilder.py neu.kicad_pcb alt.kicad_pcb dc.pkl hf.pkl zielordner
```
