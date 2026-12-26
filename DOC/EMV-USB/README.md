# USB-Leitungen: Impedanz und Abstrahlung (Feldsimulation)

Diese Seite untersucht das USB-Paar der S3-Platine (KM217-WiFi, 2 Lagen, 1,51 mm FR4):

1. Leitungsimpedanz entlang der Bahn (single-ended und differenziell)
2. was das für USB 2.0 Full-Speed bedeutet
3. die Abstrahlung bei guter und schlechter Anpassung und bei streuendem FR4
4. die Abstrahlung mit 1 m USB-Kabel und die Schirmanbindung über R60
5. als Ergänzung die Richtcharakteristik der WLAN-Antenne des ESP32-S3-WROOM-1 auf dieser Platine

Stand des Layouts: main vom 24.12.2026. Werkzeuge: eigener 2D-Feldlöser für die Querschnitte und [openEMS](https://www.openems.de) (FDTD, v0.37.0-114) für die 3D-Simulation. Die Skripte liegen in [`sim/`](sim/).

Signalpfad: J2 (Mini-USB) → U3 (TVS SRV05-4, im Signalweg) → JP1/JP2 (gebrückt 1-2) → ESP_USB± auf F.Cu (≈75 mm, 0,2 mm breit, D− mit Mäander) → R69/R70 (2,2 Ω) → U1 (ESP32-S3, IO19/IO20).

## Ergebnis

- **Die Impedanz liegt deutlich über 90 Ω.** Auf den geraden F.Cu-Strecken beträgt sie 116–140 Ω differenziell (Median 126 Ω) und 90–110 Ω single-ended. Am D−-Mäander und am 45°-Stück vor R69 steigt Zdiff bis etwa 250 Ω, im B.Cu-Stück an der TVS liegt sie bei etwa 190 Ω.
- **Für USB Full-Speed (12 Mbit/s) ist das unkritisch.** Der ESP32-S3 kann nur Full-Speed. Bei mindestens 4 ns Flankenzeit ist der rund 92 mm lange Pfad mit etwa 0,5 ns Laufzeit elektrisch kurz, Reflexionen klingen innerhalb der Flanke ab. Für High-Speed (480 Mbit/s) wäre die Führung ungeeignet, das spielt hier aber keine Rolle.
- **Abstrahlung der Platine (ohne Kabel):** In allen untersuchten Fällen liegt sie **mindestens 29 dB unter CISPR 32 Klasse B** (10 m). Am meisten strahlt nicht die fehlangepasste Leitung, sondern ein **Flanken-Ungleichgewicht zwischen D+ und D−**, weil es Gleichtakt erzeugt.
- **Anpassung** (Quelle und Abschluss) ändert das Maximum um 1 bis 10 dB, ausgehend von sehr kleinen Werten. **FR4-Streuung** (εr 4,2–4,8, tanδ 0,02–0,03) ändert es um höchstens 0,7 dB.
- **WLAN-Antenne:** Auf der Platine strahlt das Modul bevorzugt nach links (USB-Seite) und senkrecht zur Platine, mit höchstens 3,9 dBi Richtfaktor. Nach rechts, zur Modulseite hin, liegt in der Platinenebene ein tiefer Einbruch (etwa −15 dBi). Der Strahlungswirkungsgrad beträgt im Modell 76–86 % auf der Platine und 90 % beim Modul allein.
- **Mit 1 m USB-Kabel** steigt die Abstrahlung bei 40 bis 150 MHz um 20 bis 45 dB, darüber meist um 10 bis 30 dB. Das Kabel ist also die eigentliche Antenne. **R60 mit 10 nF parallel wirkt praktisch wie ein Kurzschluss** (Unterschied meist unter 1 dB). Gegenüber 22 Ω allein sinkt die stärkste Linie um 114 MHz um etwa 10 dB, ein Gewinn bei allen Frequenzen ist es nicht. Siehe [Abschnitt 4](#4-usb-kabel-und-schirmanbindung-r60).

## 1. Leitungsimpedanz

### Verfahren

Alle 0,5 mm entlang D+ wird ein Querschnitt senkrecht zur Bahn aus dem Layout geschnitten, ±5 mm breit, mit dem tatsächlichen Kupfer beider Lagen: D+, D−, GND-Füllung auf F.Cu (koplanar) und GND auf B.Cu, einschließlich der Schlitze durch kreuzende Leitungen. Für jeden Querschnitt berechnet ein 2D-Finite-Volumen-Löser die Kapazitätsmatrix mit und ohne Dielektrikum (εr 4,5). Daraus folgen die Induktivitätsmatrix und die modalen Impedanzen:

- Z_odd, Z_even aus Gegen- und Gleichtakt-Kapazität und -Induktivität
- **Z_diff = 2·Z_odd**, **Z_cm = Z_even/2**
- **Z_se = √(Z_odd·Z_even)**, die übliche Angabe für die Einzelimpedanz einer gekoppelten Leitung

Gegenprobe: Eine einzelne Microstrip mit 0,2 mm auf 1,51 mm FR4 ergibt 136 Ω, Hammerstad-Jensen 144 Ω. Die Abweichung von etwa 5 % kommt vom endlichen Rechengebiet.

Einschränkungen: Andere Signalleitungen werden nicht als Masse gewertet. Über schmalen, quer laufenden Schlitzen tut der 2D-Schnitt so, als liefe die Leitung beliebig lange ohne Masse darunter. Der lokale Sprung ist dort also überzeichnet, die Spitzen sind Tendenzen.

### Ergebnis

![Impedanzverlauf entlang der Bahn](06_impedanz_verlauf.png)

![Impedanz als Heatmap](05_impedanz_heatmap.png)

| Abschnitt | Z_diff | Z_se | Z_cm | Anmerkung |
|---|---|---|---|---|
| B.Cu, J2-Via → U3 → JP1 | 156–245 Ω (Median 193 Ω) | 82–135 Ω | 43–77 Ω | D+ und D− weit auseinander, 57 % ohne F.Cu-Masse gegenüber |
| F.Cu, gerade Strecken | 116–140 Ω (Median 126 Ω) | 90–110 Ω | 68–100 Ω | koplanare GND 0,25 mm neben dem Paar |
| F.Cu, D−-Mäander | bis 250 Ω | bis 157 Ω | bis 134 Ω | Paar läuft auseinander |
| F.Cu, 45° vor R69 | bis 248 Ω | bis 155 Ω | | Paar läuft auseinander, Pads |

Auf 19 % des F.Cu-Wegs liegt auf B.Cu keine Masse direkt unter D+ (in der Grafik rot hinterlegt). Das sind die Kreuzungen mit vertikalen B.Cu-Leitungen.

### Was 90 Ω bräuchte

Mit demselben Löser für eine gerade Strecke mit koplanarer Masse auf F.Cu und durchgehender Masse auf B.Cu:

| Leiterbreite | Spalt im Paar | Abstand zur GND-Fläche | Z_diff | Z_se |
|---|---|---|---|---|
| 0,2 mm | 0,25 mm | 0,25 mm (heute) | 134 Ω | 93 Ω |
| 0,2 mm | 0,25 mm | keine koplanare GND | 145 Ω | 120 Ω |
| 0,3 mm | 0,15 mm | 0,15 mm | 99 Ω | 72 Ω |
| 0,4 mm | 0,15 mm | 0,15 mm | 91 Ω | 66 Ω |
| 0,5 mm | 0,15 mm | 0,15 mm | 85 Ω | 62 Ω |

90 Ω sind auf diesem Lagenaufbau also nur mit breiten, eng gekoppelten Leitern und dicht anliegender koplanarer Masse erreichbar. Für Full-Speed ist das nicht nötig (siehe unten).

## 2. Auswirkung auf USB 2.0

| Größe | Wert | Quelle |
|---|---|---|
| Datenrate ESP32-S3 | 12 Mbit/s (Full-Speed), kein High-Speed | ESP32-S3 Datenblatt |
| Flankenzeit FS-Treiber | 4–20 ns (10–90 %) | USB 2.0, Kap. 7, Tab. 7-8 |
| Treiberimpedanz FS inkl. Serienwiderstand | 28–44 Ω je Leitung | USB 2.0, Kap. 7.1.1.1 |
| Kabelimpedanz | 90 Ω ±15 % differenziell | USB 2.0, Kap. 6 |
| Pfadlänge J2 → U1 | ≈ 92 mm | Layout |
| Laufzeit (εeff,odd ≈ 2,74) | ≈ 0,5 ns | 2D-Löser |

**Elektrisch kurz:** Eine Leitung gilt als kritisch, wenn ihre Laufzeit etwa ein Sechstel der Flankenzeit übersteigt, bei 4 ns also etwa 0,67 ns. Mit 0,5 ns ist der Pfad selbst bei der schnellsten zulässigen Flanke darunter. Der Signalverlauf wird vom Treiber, von den Kapazitäten (TVS, Pin) und vom Kabel bestimmt, nicht von der Leiterbahn.

**Reflexion am Übergang Kabel → Platine:** Γ = (126 − 90)/(126 + 90) ≈ 0,17. Dieser Anteil läuft in 1 ns hin und zurück und ist nach wenigen Umläufen innerhalb der Flanke abgeklungen. Die Augenöffnung bei 83 ns Bitzeit bleibt unberührt. Die Simulation bestätigt das: Sdd21 von J2 zum S3 beträgt −0,2 dB bei 30–100 MHz.

**Gleichtakt:** Die Modenwandlung im Layout ist klein, Scd21 liegt unter −45 dB. Gleichtakt entsteht vor allem, wenn die Flanken von D+ und D− nicht gleich sind, und davon hängt die Abstrahlung ab (Abschnitt 3). Der Längenabgleich per Mäander ist deshalb sinnvoll, auch wenn er die Impedanz örtlich anhebt.

**High-Speed (nur zur Einordnung):** Bei 480 Mbit/s und etwa 500 ps Flanken wäre der Pfad elektrisch lang, und die Impedanzsprünge von 126 bis 250 Ω würden das Augendiagramm schließen. Für ein späteres HS-fähiges Derivat bräuchte es die Geometrie aus der Tabelle oben oder einen 4-Lagen-Aufbau.

**Fazit:** Die USB-Führung ist für den ESP32-S3 geeignet. Eine Impedanzkorrektur bringt für Full-Speed nichts messbares. Symmetrie (gleiche Länge, gleiche Umgebung, gleiche TVS-Kapazität je Leitung) ist wichtiger.

## 3. Abstrahlung

### Modell

![Modell](00_modell.png)

- **Geometrie** direkt aus `KM217-WiFi.kicad_pcb`: ganze Platine mit Kontur, GND-Füllungen beider Lagen mit allen Freistellungen und Schlitzen, alle GND-Vias, der komplette USB-Pfad einschließlich der offenen CP2102N-Stichleitungen (Net-(JP1-B), Net-(JP2-B)) als schwebendes Kupfer. Andere Signalleitungen sind nur als Aussparung in der Masse enthalten.
- **Gitter** 0,2 mm im Leitungsbereich, sonst 0,5 mm, 60 mm Luft, PML-Rand, 4,1 Mio Zellen. Die Bahnen werden mit erzwungenem Zusammenhang und mindestens einer freien Zelle zu GND und zum Nachbarnetz gerastert. Das 45°-Paar liegt dadurch im Modell lokal etwa 0,1 mm weiter auseinander.
- **Vier Ports:** D+ und D− an J2 gegen den Steckerkörper (Referenzplatte, verbunden mit J2-Pin 5) sowie D+ und D− an U1 gegen die Modul-GND (Platte 0,4 mm über F.Cu, verbunden über Pin 1, Pin 40 und EP).
- **Bauteile** werden nachträglich eingerechnet: R69/R70 2,2 Ω (Stand bis v2.0.7, danach 22 Ω bestückt) in Reihe zum Treiber, TVS 3 pF je Leitung an J2, ESP32-S3-Pin 4 pF.
- **Superposition:** Je FR4-Variante vier Läufe, in jedem ein Port angeregt und die übrigen mit 50 Ω abgeschlossen. Aus S-Matrix und Fernfeld je Port lassen sich beliebige Quellen und Abschlüsse ohne neue Läufe nachrechnen.
- **FR4-Varianten:** εr 4,2 / 4,5 / 4,8 bei tanδ 0,02 sowie tanδ 0,03 bei εr 4,5.
- **Prüfung des Fernfelds:** Die Auswertefläche liegt 10 mm vor dem Kupfer in einem gleichmäßigen 2-mm-Gitter. Drei Gegenproben sichern sie ab:
    - Ein verlustfreier 1,1-m-Leiter strahlt zwischen 90 und 600 MHz 94–103 % der eingespeisten Leistung ab.
    - Mit einer zweiten Fläche in 20 mm Abstand ändern sich die Maximalwerte des USB-Modells zwischen 30 und 900 MHz um höchstens 1 dB (Gegentakt und Gleichtakt).
    - Ab etwa 250 MHz stimmt auch die Leistung durch die Fläche mit der Leistung im Fernfeld überein. Darunter strahlt die Platine so wenig, dass dieser Vergleich im Rechenrauschen untergeht.
- **Auswertebereich** bis 920 MHz. Darüber endet das Spektrum der Anregung, und die Energiebilanz geht nicht mehr auf.

### Szenarien

Full-Speed-Dauerwechsel J/K (6-MHz-Rechteck, ungünstigster Fall mit Spektrallinien), 0–3,3 V, Flanken 4 ns.

| Fall | Quelle | Quellimpedanz | Abschluss Gegenseite | max. E in 10 m | Abstand zu CISPR 32 B |
|---|---|---|---|---|---|
| A | S3 | 45 + 2,2 Ω | 45 Ω/Leitung (Kabel 90 Ω diff.) | −6,6 dBµV/m bei 906 MHz | 43,6 dB |
| B | S3 | 10 + 2,2 Ω | 45 Ω/Leitung | −0,1 dBµV/m bei 906 MHz | 37,1 dB |
| C | S3 | 45 + 2,2 Ω | 150 Ω/Leitung (300 Ω diff.) | −5,4 dBµV/m bei 906 MHz | 42,4 dB |
| D | S3 | 10 + 2,2 Ω | 150 Ω/Leitung | 3,3 dBµV/m bei 906 MHz | 33,7 dB |
| E | S3, Flanken D+/D− 4,0/4,4 ns, 0,3 ns Versatz | 45 + 2,2 Ω | 45 Ω/Leitung | 7,5 dBµV/m bei 834 MHz | 29,5 dB |
| F | Host über J2 | 45 Ω | S3 hochohmig + 4 pF | −7,6 dBµV/m bei 702 MHz | 44,6 dB |

Freiraum, Maximum über alle Richtungen, Effektivwert der Spektrallinie. Bei Messung über leitendem Boden kommen bis zu 6 dB hinzu. Der Dauerwechsel ist gegenüber dem Quasi-Peak-Grenzwert konservativ.

![Szenarien gegen CISPR 32](04_szenarien_cispr.png)

### Gegentakt, Gleichtakt und FR4

![Feldstärke je Volt, DM und CM](02_transfer_dm_cm.png)

Pro Volt strahlt Gleichtakt auf dem Paar bei 100–300 MHz etwa 29 dB stärker als Gegentakt, bei 900 MHz noch etwa 22 dB. Die Platine wirkt dann als kurzer Dipol. FR4-Einfluss auf das Maximum des Spektrums und, als größte Abweichung einer einzelnen Linie (bis 20 dB unter dem Maximum):

| Fall | εr 4,2 / tanδ 0,02 | εr 4,8 / tanδ 0,02 | εr 4,5 / tanδ 0,03 | größte Einzelabweichung |
|---|---|---|---|---|
| A | 0,3 dB | −0,5 dB | −0,1 dB | 3,5 dB |
| B | 0,5 dB | −0,7 dB | −0,1 dB | 3,4 dB |
| C | 0,2 dB | −0,4 dB | −0,1 dB | 4,5 dB |
| D | −0,2 dB | −0,2 dB | −0,2 dB | 0,9 dB |
| E | 0,4 dB | −0,3 dB | 0,0 dB | 0,7 dB |
| F | −0,3 dB | 0,1 dB | −0,1 dB | 5,2 dB |

Die großen Einzelabweichungen treten in den Einbrüchen des Flankenspektrums und unter 80 MHz auf, wo die Feldstärken 50 dB unter dem Grenzwert liegen und das Rechenrauschen mitspielt.

### Mixed-Mode-S-Parameter

| f | Sdd11 (J2) | Sdd21 (J2 → S3) | Scd21 (DM → CM) |
|---|---|---|---|
| 30 MHz | −28,6 dB | −0,19 dB | −56,0 dB |
| 47 MHz | −25,6 dB | −0,19 dB | −52,7 dB |
| 97 MHz | −20,0 dB | −0,22 dB | −45,8 dB |
| 487 MHz | −9,8 dB | −0,63 dB | −45,0 dB |

Bezug 100 Ω differenziell und 25 Ω Gleichtakt. Sdd11 ist gegen 100 Ω angegeben. Gegen 90 Ω wäre die Fehlanpassung etwas größer, aber ebenso unkritisch.

![S-Parameter](01_sparam_mixed.png)

### Abstrahlcharakteristik

![Orientierung und 3D-Keulen](03b_pattern_3d.png)

![Abstrahlcharakteristik](03_pattern.png)

θ = 0° über der Bestückseite (+z), φ = 0° in Platinenlängsrichtung von J2 zum Modul (+x), φ = 90° zur Steckzunge (+y, KiCad-Koordinaten). Die 3D-Bilder oben zeigen das Koordinatensystem an der Platine und die Keulen mit linearem Radius. Ab etwa 300 MHz zeigt Gleichtakt das Bild eines Dipols längs der Platine mit Einbrüchen bei φ = 0°/180°, θ = 90°, bei 900 MHz gilt das auch für Gegentakt. Gegentakt strahlt bei 100 und 300 MHz vor allem zur Bestückseite. Die Form der Diagramme ist ab etwa 250 MHz auf 1 dB belastbar. Bei 100 MHz stimmt das Maximum, die Form dagegen nur auf etwa 2 dB (Gegentakt) bis 4 dB (Gleichtakt).

## 4. USB-Kabel und Schirmanbindung R60

Der Schirm der Buchse J2 liegt über R60 (22 Ω) an GND. Verglichen werden drei Varianten: 22 Ω wie heute, 22 Ω mit 10 nF parallel und 0 Ω.

### Modell

- Platine wie in Abschnitt 3, dazu das Schirmblech von J2 und ein 1 m langes, gerade nach oben abgehendes USB-Kabel im Freiraum: Schirm als geschlossenes Rohr, darin D+, D− und die Kabelmasse.
- Host-Seite: D+ und D− sind je Leitung mit dem Wellenwiderstand des Modellkabels gegen die Kabelmasse abgeschlossen, Schirm und Kabelmasse sind dort verbunden. Der Host selbst (PC, Netzleitung) fehlt.
- Ports an U1 D+, U1 D− und R60. Alle drei Varianten stammen aus denselben drei Läufen und unterscheiden sich nur in der eingerechneten Impedanz von R60. Der 10-nF-Kondensator ist ideal, ohne Eigeninduktivität.
- **Prüfung:** Vorwärts- und Rückwärtsübertragung zwischen den Ports stimmen auf 0,5 dB überein. Für die Läufe mit Anregung an D+ und D− passt die Strahlungsleistung von etwa 100 bis 840 MHz überwiegend auf 20 % zur Leistung durch die Auswertefläche. Der Lauf mit Anregung an R60 endete am Zeitschrittlimit bei −48 statt −50 dB Restenergie, schmale Resonanzspitzen sind deshalb in der Höhe unsicher.

### Vergleich

![Szenarien mit Kabel](09_kabel_szenarien.png)

| Fall | | 22 Ω (heute) | 22 Ω ∥ 10 nF | 0 Ω | ohne Kabel |
|---|---|---|---|---|---|
| A: Treiber 45 Ω | max. E in 10 m | 26,2 dBµV/m (114 MHz) | 20,0 dBµV/m (486 MHz) | 19,9 dBµV/m (486 MHz) | −6,6 dBµV/m |
| | Abstand zu CISPR 32 B | 3,8 dB | 11,5 dB | 10,8 dB | 43,6 dB |
| B: Treiber 10 Ω | max. E in 10 m | 29,2 dBµV/m (114 MHz) | 25,0 dBµV/m (486 MHz) | 25,0 dBµV/m (66 MHz) | −0,1 dBµV/m |
| | Abstand zu CISPR 32 B | 0,8 dB | 5,8 dB | 5,0 dB | 37,1 dB |
| E: ungleiche Flanken | max. E in 10 m | 23,9 dBµV/m (114 MHz) | 30,3 dBµV/m (486 MHz) | 30,2 dBµV/m (486 MHz) | 7,5 dBµV/m |
| | Abstand zu CISPR 32 B | 6,1 dB | 6,7 dB | 6,8 dB | 29,5 dB |
| E*: nur Gleichtakt von E | max. E in 10 m | 20,4 dBµV/m (246 MHz) | 31,0 dBµV/m (486 MHz) | 30,9 dBµV/m (486 MHz) | 7,2 dBµV/m |
| | Abstand zu CISPR 32 B | 9,9 dB | 6,0 dB | 6,1 dB | 29,8 dB |

![Übertragung Quelle zu Feld](10_kabel_transfer.png)

- **22 Ω ∥ 10 nF und 0 Ω sind gleichwertig.** Der Unterschied liegt meist unter 1 dB, nur um 66 MHz erreicht er beim Gleichtakt 4 dB. 10 nF haben bei 30 MHz nur noch etwa 0,5 Ω. Der Kondensator bringt also die HF-Wirkung des Kurzschlusses, ohne den Schirm bei Gleichstrom und Netzfrequenz niederohmig mit GND zu verbinden.
- **Unter 100 MHz** strahlt Gleichtakt mit niederohmigem Schirm im Mittel etwa 8 dB weniger. Bei Gegentakt ist der Unterschied dort klein.
- **Um 114 MHz** liegt mit 22 Ω die stärkste Linie. Dort ist die Anordnung aus Schirm und Platine etwa eine halbe Wellenlänge lang. Ein niederohmiger Schirm senkt diese Linie um etwa 10 dB (Fälle A und B).
- **Über 230 MHz** hängt es von der Frequenz ab. Bei 342, 486 und 630 MHz strahlt die niederohmige Variante 10 bis 15 dB stärker. Kabelmasse und Schirm sind dann an beiden Enden verbunden und bilden einen Resonator. Das Modellkabel ist verlustfrei und mit Luft gefüllt, ein echtes Kabel dämpft diese Spitzen und verschiebt sie zu tieferen Frequenzen. Die 22 Ω bedämpfen sie.

### Aussagekraft

Der Vergleich der drei Varianten ist belastbar, die absoluten Abstände zum Grenzwert sind es nicht:

- D+ und D− liegen im Modellkabel nebeneinander und leicht außermittig, nicht verdrillt. Dadurch wird ein Teil des Gegentaktsignals auf den Schirm gekoppelt, die Fälle A und B sind also zu hoch. Fall E* zeigt, was bei einem ideal symmetrischen Kabel übrig bleibt.
- Der Dauerwechsel ist der ungünstigste Fall. Im Betrieb dient USB nur zum Programmieren und Debuggen.
- Unter etwa 100 MHz ist das Fernfeld des Kabelmodells nur über das USB-Modell ohne Kabel abgesichert.
- Andere Kabellängen verschieben die Resonanzen. Bei 2 m liegt die erste etwa bei der halben Frequenz.

## 5. WLAN-Antenne des ESP32-S3-WROOM-1

### Modell

- **Antenne:** Meander-Inverted-F auf der Moduloberseite, Leiterzug nach dem Lagenbild des Moduls übernommen (Genauigkeit etwa ±0,1 mm, Leiterbreite 0,75 mm). Speisung und Kurzschluss liegen rechts, das offene Ende links. Die Antennenzone ist 6 mm tief und ragt über die Platinen-Oberkante hinaus.
- **Modul:** Träger 0,8 mm FR4 (εr 4,4, tanδ 0,015, angenommen), GND-Fläche bis zur Antennenkante, Schirmblech als leitender Quader (Gesamthöhe 3,1 mm laut Datenblatt), über Pin 1, Pin 40 und das EP mit der Platinenmasse verbunden.
- **Hauptplatine:** Kontur, GND-Füllungen beider Lagen und 449 GND-Vias aus der `.kicad_pcb`, FR4 εr 4,5, tanδ 0,02. Signalleitungen sind nicht enthalten.
- **Speisung:** 50-Ω-Port direkt am Antennenfußpunkt. Das Anpassnetz auf dem Modul ist unbekannt und fehlt deshalb.
- **Vergleich:** das Modul allein im Freiraum.
- Gitter 0,25 mm an der Antenne, sonst bis 3 mm, 60 mm Luft, 1,1 Mio. Zellen, etwa 7 min je Lauf.

### Fußpunkt

![S11 und Fußpunktimpedanz](07_antenne_s11.png)

Am 50-Ω-Port liegt das Reflexionsminimum auf der Platine bei etwa 2,45 GHz mit −7 dB, die Fußpunktimpedanz beträgt dort etwa 77 − j57 Ω. Das Modul allein hat sein Minimum bei 2,57 GHz mit −5 dB. Die Resonanz liegt also im WLAN-Band, die Feinanpassung übernimmt im echten Modul ein eigenes Netzwerk. Die Wirkungsgrade unten gelten deshalb für die angenommene Leistung am Fußpunkt (Strahlungswirkungsgrad), nicht für den Gewinn im Betrieb.

### Richtcharakteristik bei 2,442 GHz

![Schnitte](08_antenne_schnitte.png)

![3D-Keule](08b_antenne_3d.png)

| | auf KM271-Platine | Modul allein |
|---|---|---|
| max. Richtfaktor | 3,9 dBi (Richtung Lötseite, nach links) | 1,9 dBi |
| Strahlungswirkungsgrad (Modell) | 76–86 % | 90 % |
| max. Gewinn bezogen auf die angenommene Leistung | 3,1 dBi | 1,4 dBi |

- **Prüfung:** Dieselben Modelle ohne Verluste strahlen 105 % (Platine) und 110 % (Modul allein) der eingespeisten Leistung ab. Die Wirkungsgrade sind damit auf etwa 5 bis 10 % genau.
- **In der Platinenebene** strahlt die Platine am stärksten nach links zur USB-Seite (+3 dBi). Zur Antennenkante und zur Steckzunge liegt sie bei etwa −4 dBi. Nach rechts, zur Modulseite, liegt ein tiefer Einbruch (−13 bis −16 dBi).
- **Senkrecht zur Platine** sind es +2 dBi zur Bestückseite und +3 dBi zur Lötseite.
- **Einfluss der Hauptplatine:** Das Modul allein strahlt wie ein kleiner Dipol, fast gleichmäßig nach links und rechts. Die Platinenmasse links vom Modul verschiebt die Abstrahlung nach links. Der Wirkungsgrad sinkt durch die Verluste im FR4 der Hauptplatine leicht, er bricht aber nicht ein.
- **FR4-Streuung der Hauptplatine** ändert das Diagramm vor allem im Einbruch rechts. Der höchste Richtfaktor liegt zwischen 3,9 und 4,3 dBi, der Strahlungswirkungsgrad zwischen 60 und 86 %. Die dünnen Linien in den Diagrammen zeigen die Varianten.

| Platine | Minimum S11 | max. Richtfaktor | Strahlungswirkungsgrad 2,412 / 2,442 / 2,472 GHz |
|---|---|---|---|
| εr 4,5 / tanδ 0,02 (nominal) | 2,445 GHz | 3,9 dBi | 86 / 83 / 76 % |
| εr 4,2 / tanδ 0,02 | 2,485 GHz | 4,1 dBi | 86 / 85 / 83 % |
| εr 4,8 / tanδ 0,02 | 2,40 GHz (zweites bei 2,71 GHz) | 4,3 dBi | 80 / 71 / 60 % |
| εr 4,5 / tanδ 0,03 | 2,445 GHz | 3,9 dBi | 82 / 78 / 71 % |

- **Einbausituation:** Die Logamatic, Gehäuse und Kabel sind nicht modelliert. Metallteile in wenigen Zentimetern Abstand verändern das Diagramm stärker als jede der hier untersuchten Platinendetails.

## Befunde fürs Layout

1. **Symmetrie vor Impedanz:** Gleiche Länge und gleiche Umgebung für D+ und D− senken die Abstrahlung mehr als eine 90-Ω-Führung.
2. **GND-Insel unter U1 (B.Cu, x 146–149, y 99–110):** Ein erster Modellansatz mit Port-Bezug auf diese Fläche ergab −4 dB Kopplung zwischen D+ und D−, weil die Insel nur über wenige Vias angebunden ist. Für USB ist das unkritisch, weil der S3 sich auf die Modul-GND bezieht. Für andere Signale am Modulrand würde ein weiteres GND-Via helfen.
3. **Schirm über R60 (22 Ω):** 10 nF parallel zu R60 wirken bei HF wie ein Kurzschluss und senken die stärkste Linie um 114 MHz um etwa 10 dB, können aber oberhalb von 300 MHz einzelne Resonanzen anheben. Empfehlung: einen Kondensatorplatz parallel zu R60 vorsehen und die Bestückung am Prototyp mit Kabel messen. Kritisch ist es nicht, weil USB nur kurzzeitig zum Programmieren und Debuggen genutzt wird.

## Grenzen und nächste Schritte

- **Kabelmodell:** Verdrillung, Dielektrikum, Schirmgeflecht und der Host fehlen (siehe Abschnitt 4). Der Ferritkern vieler Kabel ist ebenfalls nicht enthalten.
- **Gegenprobe am Prototyp:** Nahfeldsonde und Spektrumanalysator (z. B. tinySA) am Paar sowie eine Stromzange am Kabel.
- **Andere Netze:** Übersprechen auf den parallel laufenden Bus und die Abstrahlung von Buck-Schaltknoten und SPI sind nicht enthalten.

## Reproduzieren

openEMS mit Python-Anbindung installieren (Build-Rezept: [sim/BUILD.md](sim/BUILD.md)), dann aus dem Repo-Wurzelverzeichnis:

```bash
# 3D: vier Läufe je FR4-Variante (je ca. 6–10 min auf 4 Kernen)
DOC/EMV-USB/sim/runall.sh $PWD/KM217-WiFi/KM217-WiFi.kicad_pcb $PWD/build/emv-usb 4.5_0.02 4.2_0.02 4.8_0.02 4.5_0.03
python DOC/EMV-USB/sim/analyze_usb.py build/emv-usb build/emv-usb-out
# 2D: Leitungsimpedanz (ca. 1 min)
python DOC/EMV-USB/sim/zline.py KM217-WiFi/KM217-WiFi.kicad_pcb build/emv-usb-out
python DOC/EMV-USB/sim/plot_zline.py build/emv-usb-out/zline.pkl build/emv-usb/e4.5_t0.02_p1/geom.pkl build/emv-usb-out
# WLAN-Antenne: Platine und Modul allein (je ca. 1–7 min)
python DOC/EMV-USB/sim/antenna.py KM217-WiFi/KM217-WiFi.kicad_pcb build/ant-board
python DOC/EMV-USB/sim/antenna.py KM217-WiFi/KM217-WiFi.kicad_pcb build/ant-free --free
for v in "4.2 0.02" "4.8 0.02" "4.5 0.03"; do set -- $v; python DOC/EMV-USB/sim/antenna.py KM217-WiFi/KM217-WiFi.kicad_pcb build/ant-e$1_t$2 --eps $1 --tand $2; done
python DOC/EMV-USB/sim/plot_antenna.py build/ant-board build/ant-free build/emv-usb-out build/ant-e4.2_t0.02 build/ant-e4.8_t0.02 build/ant-e4.5_t0.03
```

Mit Kabel dauern die drei Läufe je 1 bis 4 Stunden. Sie rechnen besser in GitHub Actions: Der Workflow `.github/workflows/emv-sim.yml` führt alle Einträge aus [`sim/runs.json`](sim/runs.json) parallel im Image `ghcr.io/the78mole/openems` aus. Er startet, wenn sich `runs.json` auf einem anderen Branch als `main` ändert, oder von Hand. Jeder Lauf legt `result.pkl` und `geom.pkl` als Artefakt ab.

```bash
# Artefakte cab_p1..3 nach build/cab/p1..p3 entpacken, dann:
python DOC/EMV-USB/sim/analyze_cable.py build/cab build/emv-usb build/emv-usb-out
# Prüfung des Fernfelds an einem verlustfreien Leiter (ca. 5 min)
python DOC/EMV-USB/sim/validate_ff.py build/validate
```

Allgemein verwendbar sind `pcbgeo.py` (liest `.kicad_pcb` ohne KiCad), `raster.py`, `model.py`, `post.py`, `airmesh.py` und `zline.py`. Projektspezifisch sind `km271_usb.py` und `km271_usb_cable.py` (Netze, Brücken, Ports, Referenzplatten, Kabel) sowie `analyze_usb.py` und `analyze_cable.py` (Szenarien).
