# Simulationen zur W5500-Extension

Stand des Layouts: Commit `4a6550f` (25.12.2026, geschirmte RJ45-Buchse), Vergleich mit `w5500/v0.1.0`. Alles hier ist gerechnet, nicht gemessen.

| Thema | Ergebnis |
|---|---|
| [Versorgung](#1-versorgung-aus-dem-hauptboard) | Der W5500 bekommt mindestens 3,29 V, solange der Innenwiderstand der Buderus-5-V höchstens 1,5 Ω beträgt |
| [Quarz](#2-quarz) | ±41 ppm im ungünstigsten Fall, erlaubt sind ±50 ppm |
| [Ethernet-Abschluss](#3-ethernet-abschluss) | Rückflussdämpfung mindestens 17,5 dB von 2 bis 80 MHz, über der Grenze der Norm |
| [Gleichtakt und Stoß](#4-gleichtakt-und-stoßspannung) | Die Kondensatoren haben bei 2,1 kV Spitze ausreichend Reserve |
| [Leistung WLAN gegen Ethernet](#6-leistungsaufnahme-wlan-gegen-ethernet) | Ethernet kostet im Mittel rund 100 mA mehr aus der Buderus-5-V als WLAN mit Energiesparen, die Spitze sinkt aber von 359 auf 197 mA, sobald WLAN aus ist |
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

## 6. Leistungsaufnahme: WLAN gegen Ethernet

Strom aus der 5-V-Schiene der Buderus, ohne USB und ohne PoE. Gerechnet mit 5,0 V und 1 Ω Innenwiderstand, inklusive D9 und Schaltregler.

![Leistungsaufnahme](9_leistung_wlan_eth.png)

| Betriebsart | Mittel an 3,3 V | Mittel aus 5 V | Leistung | Spitze an 3,3 V | Spitze aus 5 V | Steckplatz bei Spitze | geregelt bis Ri |
|---|---|---|---|---|---|---|---|
| Nur WLAN, Energiesparen an | 69 mA | 54 mA | 0,27 W | 420 mA | 359 mA | 4,64 V | 2,6 Ω |
| Nur WLAN, Energiesparen aus | 127 mA | 100 mA | 0,50 W | 420 mA | 359 mA | 4,64 V | 2,6 Ω |
| Nur Ethernet 100 Mbit/s | 198 mA | 157 mA | 0,78 W | 246 mA | 197 mA | 4,80 V | 5,0 Ω |
| Nur Ethernet 10 Mbit/s | 143 mA | 112 mA | 0,56 W | 191 mA | 151 mA | 4,85 V | 6,6 Ω |
| Beides aktiv, Energiesparen an | 207 mA | 164 mA | 0,82 W | 558 mA | 510 mA | 4,49 V | 1,8 Ω |
| Beides aktiv, Energiesparen aus | 265 mA | 214 mA | 1,07 W | 558 mA | 510 mA | 4,49 V | 1,8 Ω |
| WLAN aktiv, Ethernet ohne Kabel | 192 mA | 152 mA | 0,76 W | 485 mA | 428 mA | 4,57 V | 2,1 Ω |
| WLAN aktiv, W5500 in Power Down | 140 mA | 110 mA | 0,55 W | 433 mA | 373 mA | 4,63 V | 2,5 Ω |

Die letzten beiden Zeilen gelten mit ausgeschaltetem Energiesparen.

- **Mittelwert:** Ethernet braucht mehr als WLAN, weil der W5500 bei 100 Mbit/s auch ohne Datenverkehr 128 mA zieht. WLAN empfängt im Energiesparmodus nur kurz.
- **Spitze:** Für eine schwache 5-V-Schiene zählt die Spitze. Ohne WLAN fallen die Sendespitzen weg, die Schiene darf dann bis zu 5 Ω Innenwiderstand haben statt 2,6 Ω.
- **Ungünstigster Fall ist beides zugleich.** So arbeitet die Firmware von dewenni in v6.2.1: `setupWiFi()` startet immer, `setupETH()` kommt dazu, und bei stehender Ethernet-Verbindung bleibt das WLAN an. Dann liegt die Grenze mit 1,8 Ω unter den 2 Ω, die [KM271-SYS-011](../../../../KM217-WiFi/req/01_system_requirements.sdoc) für das Hauptboard fordert.
- **10 Mbit/s** spart gegenüber 100 Mbit/s rund 45 mA aus der 5-V-Schiene. Für KM271, MQTT und Weboberfläche reicht das, die Firmware müsste es aber fest einstellen (Register PHYCFGR).

Empfehlung: WLAN abschalten, sobald Ethernet verbunden ist, und erst bei Verlust der Verbindung wieder einschalten.

### Annahmen

| Größe | Wert | Herkunft |
|---|---|---|
| ESP32-S3 und Rest, Funk aus | 60 mA, Spitze 108 mA | Annahme wie in [Power-Analysis](../../../../DOC/Power-Analysis/README.md), Datenblatt nennt 33 bis 108 mA |
| WLAN Empfang, Senden | 95 mA, 355 mA | Datenblatt ESP32-S3-WROOM-1 |
| Zeitanteile WLAN | Energiesparen aus: Empfang immer, 2 % Senden. An: 10 % Empfang, 1 % Senden | Annahme |
| W5500 | 128 / 132 mA bei 100 Mbit/s, 75 / 79 mA bei 10 Mbit/s, 65 mA ohne Kabel, 13 mA in Power Down | Datenblatt Kapitel 5.4, typische Werte |
| LEDs der Extension | 8 mA bei 100 Mbit/s, 6 mA bei 10 Mbit/s | aus den Vorwiderständen |
| Wirkungsgrad TPS62162 | 91 bis 92,5 % zwischen 100 und 400 mA | Datenblatt Bild 12, abgelesen |

Nicht gemessen. Beim Mittelwert machen Prozessorlast und Funkverkehr leicht ±30 mA aus. Das W5500-Datenblatt nennt keine Maximalwerte und sagt nicht, ob der Strom durch den Übertrager enthalten ist, der reale Wert kann also höher liegen. Die Spitzenwerte sind der eingeschwungene Zustand. Einzelne kurze WLAN-Pakete dämpfen die Elkos auf dem Hauptboard. Zur Kontrolle: Die Simulation aus Abschnitt 1 liefert mit denselben Lasten 348 und 487 mA statt 359 und 510 mA, weil sie einen etwas höheren Wirkungsgrad ansetzt.

## Skripte

`skripte/s1_power.py` bis `s5_leistung.py` brauchen Python mit numpy und matplotlib, alle außer `s2_xtal.py` und `s5_leistung.py` auch ngspice. `skripte/gnd/` liest die `.kicad_pcb` direkt und braucht zusätzlich scipy und shapely:

```bash
python3 faelle.py neu.kicad_pcb alt.kicad_pcb dc.pkl 0.1 dc
python3 faelle.py neu.kicad_pcb alt.kicad_pcb hf.pkl 0.1 hf
python3 bilder.py neu.kicad_pcb alt.kicad_pcb dc.pkl hf.pkl zielordner
```
