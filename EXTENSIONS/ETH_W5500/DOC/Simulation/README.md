# Simulationen zur W5500-Extension

Stand des Layouts: Commit `82b0733` (25.12.2026, mit R24 und D12 am Schirm), Vergleich mit `w5500/v0.1.0`. Alles hier ist gerechnet, nicht gemessen.

| Thema | Ergebnis |
|---|---|
| [Versorgung](#1-versorgung-aus-dem-hauptboard) | Der W5500 bekommt mindestens 3,29 V, solange der Innenwiderstand der Buderus-5-V höchstens 1,5 Ω beträgt |
| [Quarz](#2-quarz) | ±41 ppm im ungünstigsten Fall, erlaubt sind ±50 ppm |
| [Ethernet-Abschluss](#3-ethernet-abschluss) | Rückflussdämpfung mindestens 17,5 dB von 2 bis 80 MHz, über der Grenze der Norm |
| [Gleichtakt und Stoß](#4-gleichtakt-und-stoßspannung) | Die Kondensatoren haben bei 2,1 kV Spitze ausreichend Reserve |
| [Leistung WLAN gegen Ethernet](#6-leistungsaufnahme-wlan-gegen-ethernet) | Ethernet kostet im Mittel rund 100 mA mehr aus der Buderus-5-V als WLAN mit Energiesparen, die Spitze sinkt aber von 359 auf 197 mA, sobald WLAN aus ist |
| [Abstrahlung](#7-abstrahlung-durch-den-spi-takt) | Mit R24 liegt SCLK bei 8 MHz im Modell 10 dB unter CISPR 32 B mit Kabel und 18 dB ohne. Bei 26,7 MHz mit Kabel bleibt keine Reserve |
| [SPI mit Serienwiderstand](#8-spi-mit-größerem-serienwiderstand) | Bei 8 MHz sind 100 Ω für R45 bis R48 unkritisch. Bei 26,7 MHz begrenzt schon heute der Rückweg über MISO |
| [Spannung an C33 und R24](#9-spannung-an-c33-und-r24) | Bei schnellen Flanken liegt die Spannung an R24. D12 begrenzt sie auf unter 100 V |
| [Strom in der GND-Fläche](#5-stromverteilung-in-der-gnd-fläche) | Gleichstrom und PoE sind unkritisch, die SPI-Rückströme liegen nahe am Stand von v0.1.0 |

## 1. Versorgung aus dem Hauptboard

![Versorgung](1_versorgung.png)

Seit v0.2.0 kommen die +3,3 V immer vom Schaltregler des Hauptboards. Simuliert ist ein Lastsprung des ESP32-S3 von 60 auf 460 mA, der W5500 zieht dabei 150 mA.

- Bis 1,5 Ω Innenwiderstand der Buderus-5-V bleibt die Spannung am W5500 bei 3,29 V.
- Ab etwa 2,2 Ω fällt sie während des Lastsprungs unter 2,97 V, die Untergrenze des W5500. Das betrifft den ESP32 genauso. Der tatsächliche Innenwiderstand ist nur geschätzt.

## 2. Quarz

![Quarz](2_quarz.png)

Y1 (C5444544, 12 pF Lastkapazität, gleiche Daten wie C9006) mit C7 = C8 = 15 pF. Bei 4 pF Streukapazität beträgt die Summe aus Lastfehlanpassung, Toleranz, Temperatur und Alterung 41 ppm. C0 und C1 des Quarzes sind typische Werte der Bauform, keine Datenblattwerte.

## 3. Ethernet-Abschluss

![Ethernet-Abschluss](3_ethernet_abschluss.png)

- RX: 105 Ω bei 10 MHz, Rückflussdämpfung mindestens 17,5 dB zwischen 2 und 80 MHz. Ohne R18/R19 wären es nur 12 dB.
- TX: 100 Ω bei 10 MHz, mindestens 17,7 dB.
- R4 = 12,4 kΩ trifft die Mitte des erlaubten Pegelfensters.
- Die TVS D11 ist mit 0,5 pF je Leitung enthalten. Der Übertrager ist ein Ersatzmodell mit angenommener Streuinduktivität.

## 4. Gleichtakt und Stoßspannung

![Gleichtakt](4_gleichtakt.png)

- Die Leitungsseite und der Schirm der Buchse sind nur über C33 (1 nF/3 kV) in Reihe mit R24 (100 Ω) mit GND verbunden. Zwischen 5 und 250 MHz liegt der Weg dadurch bei 113 bis 122 Ω, noch unter den etwa 150 Ω des Kabels. Ohne R24 wären es 13 bis 50 Ω. Das ist der Preis für die geringere Abstrahlung, siehe [Abschnitt 7](#7-abstrahlung-durch-den-spi-takt).
- Stoß mit 2,1 kV Spitze (Scheitelwert von 1500 V AC): an C33 1,95 kV, an den 4,7-nF-Kondensatoren 103 V. An R24 wären es ohne D12 rund 280 V, siehe [Abschnitt 9](#9-spannung-an-c33-und-r24).
- Das ist eine Aussage über die Kondensatoren. Die Isolationsfestigkeit der Buchse muss ein Hochspannungstest zeigen, ihr Datenblatt nennt nur 1000 V AC oder 1500 V DC.

## 5. Stromverteilung in der GND-Fläche

### Gleichstrom des W5500

![Gleichstrom W5500](5_gnd_dc_w5500.png)

| | v0.1.0 | v0.2.0 |
|---|---|---|
| GND-Pin U3.29 gegen J1.10 | 0,77 mV | 0,63 mV |
| schlechtester AGND-Pin (U3.48) gegen J1.10 | 2,71 mV | 2,47 mV |
| höchster Strom in einem Via | 40 mA | 43 mA |

Angenommen sind 150 mA: 30 mA über Pin 29 und 120 mA gleichmäßig über die GNDA-Pins und R2. Das Datenblatt nennt keine Aufteilung.

### PoE-Speisung mit 1 A

![PoE](6_gnd_poe.png)

| | v0.1.0 | v0.2.0 |
|---|---|---|
| GND J3 bis J1 | 7,6 mΩ | 14,9 mΩ |
| +5 V J3 bis J1 | nicht verglichen | 38,8 mΩ |
| höchster Strom in einem GND-Via | 0,43 A | 0,39 A |

Hin- und Rückweg zusammen verlieren 54 mV bei 1 A. Der GND-Strom läuft im Engpass unter TR1 vorbei, weil GND unter der Buchse wegen der Isolation nicht durchgehen darf. Die +5 V liegen als 1 mm breite Leitung an der Unterkante und wechseln neben J3 über zwei Vias die Lage.

### Rückstrom der SPI-Leitungen

![SCLK über der Frequenz](7_gnd_sclk_frequenz.png)

![SPI bei 20 MHz](8_gnd_spi_20MHz.png)

Schleifeninduktivität bei 20 MHz. „Ideal“ ist dasselbe Layout mit geschlossener GND-Fläche auf der Unterseite:

| Leitung | ideal | v0.1.0 | v0.2.0 |
|---|---|---|---|
| SCLK | 16,9 nH | 25,0 nH | 25,1 nH |
| MOSI | 19,4 nH | 23,1 nH | 22,8 nH |
| MISO | 19,2 nH | 22,6 nH | 22,7 nH |
| nCS | 17,6 nH | 22,0 nH | 21,9 nH |

Damit liegt das neue Layout gleichauf mit v0.1.0. Die +3,3-V-Leitung auf der Unterseite unterbricht die GND-Fläche zwischen J1 und W5500, deshalb bleibt der Abstand zum Idealwert. Schaltet eine Leitung 8 mA in 3 ns (Annahme), entstehen an den rund 8 nH über dem Idealwert bei SCLK etwa 22 mV im GND. Für die Logikpegel ist das unkritisch.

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

## 7. Abstrahlung durch den SPI-Takt

Feldsimulation mit openEMS: Extension auf dem Hauptboard mit 3,4 mm Abstand, darunter das Schirmblech des ESP32-S3-Moduls. Angeregt wird SCLK. Das Netzwerkkabel ist ein 1 m langes geschirmtes Kabel, dessen Schirm an der Buchse liegt.

![Modell](10_emv_modell.png)

![Spektrum](12_emv_spektrum.png)

Kleinster Abstand zum Grenzwert CISPR 32 Klasse B in 10 m, negativ heißt darüber:

| SCLK an der Extension | 8 MHz ohne Kabel | 8 MHz mit Kabel | 26,7 MHz ohne Kabel | 26,7 MHz mit Kabel |
|---|---|---|---|---|
| **bestückt: R24 = 100 Ω, R48 = 22 Ω, Flanke 3 ns** | 18 dB | 10 dB | 8 dB | 0 dB |
| zum Vergleich: R24 = 0 Ω | −1 dB | −8 dB | −11 dB | −18 dB |
| R48 = 47 Ω | 19 dB | 11 dB | 9 dB | 1 dB |
| R48 = 100 Ω | 22 dB | 14 dB | 11 dB | 3 dB |
| Flanke 6 ns | 24 dB | 16 dB | 14 dB | 6 dB |
| R48 = 100 Ω und Flanke 6 ns | 28 dB | 18 dB | 17 dB | 7 dB |

8 MHz nutzt die Firmware von dewenni, 26,7 MHz ist die Vorgabe von ESPHome. R48 sitzt auf dem Hauptboard.

- **Ursache:** Beide Platinen sind nur links über J1 verbunden. Liegt der Schirm über C33 direkt an GND, schwingen Extension, Schirm und Hauptboard bei rund 500 MHz wie eine Antenne.
- **R24 dämpft diese Resonanz.** Der höchste Wert sinkt um rund 18 dB mit Kabel und 19 dB ohne. Oberhalb von etwa 650 MHz strahlt die Platine mit R24 etwas stärker als ohne, bleibt dort aber unkritisch.
- **100 Ω ist ein guter Wert.** Mit Kabel ist 47 Ω um 3 dB schlechter und 220 Ω um 2 dB. Ganz ohne C33 entsteht eine neue Resonanz bei 800 MHz.
- **Kein Kondensator an SCLK:** 22 pF direkt hinter R48 machen es schlechter (3 dB statt 10 dB bei 8 MHz mit Kabel).
- Ein zweiter GND-Kontakt zwischen den Platinen wurde am 25.12.2026 verworfen.

![Schirmanbindung](11_emv_schirmanbindung.png)

### Wo der Strom fließt

![Heatmap](16_emv_stromkarte.png)

HF-Strom im Kupfer durch SCLK bei 8 MHz und 500 MHz Oberwelle, oben mit R24 = 0 Ω, unten wie bestückt, ohne Kabel:

1. SCLK und Rückstrom an J1, der einzigen Verbindung zum Hauptboard. Das bleibt.
2. GND-Brücke oberhalb von TR1 zur Schirmanbindung. Mit R24 fast weg.
3. C33 und R24 zwischen GND und Schirm. Mit R24 stark gedämpft.
4. GNDPWR unter der Buchse. Mit R24 fast weg.
5. SCLK zwischen J1 und U3. Das ist der normale Signalstrom.

### Ethernet-Paare

![Ethernet-Paare](13_emv_ethernet_paare.png)

Gerechnet sind die Leitungen zwischen TR1 und der Buchse. „Vorher“ ist das Layout `de7b653` ohne R24.

| Paar | Abstand ohne Kabel | Abstand mit Kabel | vorher ohne / mit Kabel |
|---|---|---|---|
| TX | 33 dB | 12,5 dB | 11 / 15 dB |
| RX | 28 dB | 19,5 dB | 4 / 7 dB |

Die Reflexion der Leitungen liegt bis 100 MHz unter −34 dB.

### Was die Zahlen aussagen

Belastbar ist der Vergleich zwischen den Varianten. Der absolute Abstand zum Grenzwert ist es nicht:

- Zu hoch gerechnet: Kupfer, Schirm und Kabel sind verlustfrei, die Resonanzen dadurch zu spitz. Das Spektrum ist die Hüllkurve eines Trapezes mit Dauertakt, wirklich taktet SCLK nur während der Übertragungen.
- Zu niedrig gerechnet: Die Reflexion am Boden der Messstrecke (bis 6 dB) und die übrigen SPI-Leitungen fehlen.
- Flanke 3 ns und 40 Ω Treiberwiderstand sind Annahmen. Gehäuse, Heizungsregler und ungeschirmte Kabel sind nicht im Modell.

Eine Messung am Prototyp ist nötig, vor allem zwischen 250 und 900 MHz.

Prüfung des Modells: Reziprozität der Ports besser als 0,006. Zwischen 440 und 860 MHz stimmen Fernfeld und abgestrahlte Leistung der SCLK-Läufe auf 10 %. Darüber, am Rand des angeregten Bandes, wächst die Abweichung, die Werte ab 880 MHz sind deshalb unsicher. Bei tiefen Frequenzen ist die Strahlungsleistung aus dem Nahfeld nur Rechenrauschen, das Fernfeld fällt ohne Kabel wie erwartet stetig ab.

## 8. SPI mit größerem Serienwiderstand

Die Serienwiderstände R45 bis R48 sitzen auf dem Hauptboard. Bis v2.0.7 waren es 22 Ω, danach 100 Ω. Größere Werte dämpfen die Flanken, kosten aber Zeit.

![SPI mit Serienwiderstand](14_spi_serienwiderstand.png)

Zeitreserve beim Einlesen von MISO, dem engsten Punkt der Übertragung:

| R45 bis R48 | 8 MHz typisch | 8 MHz ungünstig | 26,7 MHz typisch | 26,7 MHz ungünstig |
|---|---|---|---|---|
| 22 Ω (bis v2.0.7) | 54,4 ns | 26,6 ns | 10,6 ns | −17,1 ns |
| 100 Ω (nach v2.0.7) | 53,4 ns | 25,3 ns | 9,7 ns | −18,5 ns |
| 220 Ω | 51,6 ns | 22,7 ns | 7,9 ns | −21,0 ns |
| 470 Ω | 47,5 ns | 16,8 ns | 3,8 ns | −26,3 ns |

- Bei 8 MHz (Firmware von dewenni) sind 100 Ω ohne Einschränkung möglich.
- Bei 26,7 MHz (Vorgabe von ESPHome) kostet der Schritt von 22 auf 100 Ω nur rund 1 ns. Der ungünstige Fall ist schon mit 22 Ω negativ. Er enthält 25 ns Eingangsverzögerung im ESP32-S3 über die GPIO-Matrix. Dieser Wert ist angenommen.

## 9. Spannung an C33 und R24

![Spannung an C33 und R24](15_schirm_rc.png)

C33 und R24 teilen sich die Spannung zwischen Schirm und GND. Unter 1,6 MHz trägt C33 den größeren Teil, darüber R24. Bei einer einzelnen Flanke liegt mehr als die Hälfte der Amplitude an R24, wenn sie schneller als etwa 160 ns ist.

| Störung direkt auf den Schirm | C33 | R24 ohne D12 | R24 mit D12 |
|---|---|---|---|
| 1500 V, 50 Hz | 1500 V | 0,05 V | 0,05 V |
| Stoß 1,2/50 µs, 2,1 kV, 42 Ω | 2072 V | 297 V | 10 V |
| Burst 5/50 ns, 1 kV, 50 Ω | 252 V | 625 V | 18 V |
| ESD 8 kV Kontakt | 1082 V | 1960 V | 36 V |
| ESD 15 kV Luft, wie Kontakt gerechnet | 2029 V | 3676 V | 61 V |

- Ein normaler Widerstand 1206 ist für 200 V gebaut, kurzzeitig für 400 V. Auch spannungsfeste 1206 enden bei 700 bis 1000 V. Deshalb liegt die ESD-Diode D12 (BSD5C051U, höchstens 0,5 pF) parallel zu R24. Bei schnellen Störungen verhält sich der Schirm damit wie ohne R24.
- Mit D12 reichen die 0,5 mm Abstand des Knotens zwischen C33 und R24 zu GND. **Ohne D12 darf R24 nicht mit 100 Ω bestückt werden**, dann 0 Ω einsetzen.
- C33 bleibt in allen Fällen unter seinen 3 kV.
- GND liegt in der Rechnung fest auf Erde, das ist der ungünstigste Fall. Die ESD-Quelle ist ein Ersatzschaltbild, abgeglichen auf den Strom nach IEC 61000-4-2.

## Skripte

`skripte/s1_power.py` bis `s7_schirm_rc.py` brauchen Python mit numpy und matplotlib, alle außer `s2_xtal.py` und `s5_leistung.py` auch ngspice. `skripte/gnd/` liest die `.kicad_pcb` direkt und braucht zusätzlich scipy und shapely:

```bash
python3 faelle.py neu.kicad_pcb alt.kicad_pcb dc.pkl 0.1 dc
python3 faelle.py neu.kicad_pcb alt.kicad_pcb hf.pkl 0.1 hf   # optional dahinter neu, alt oder ideal für getrennte Läufe
python3 bilder.py neu.kicad_pcb alt.kicad_pcb dc.pkl hf.pkl zielordner
```

Die Feldsimulation läuft über den Workflow `emv-sim.yml` (startet bei Änderung von `emv/runs.json`). Auswertung der entpackten Artefakte:

```bash
python3 emv/analyze_eth.py ordner_mit_laeufen zielordner
python3 emv/abhilfe_eth.py ordner_mit_laeufen            # Tabelle der Abhilfen
python3 emv/analyze_pair.py ordner_mit_laeufen zielordner # Ethernet-Paare
python3 emv/stromkarte.py ordner_mit_laeufen ETH_W5500.kicad_pcb bild.png 500
```

Die Heatmap braucht Läufe von `model_eth.py` mit `--dump 500`.

Für den GND-Kontakt `model_eth.py` mit `--link 183.2,106.5` aufrufen.
