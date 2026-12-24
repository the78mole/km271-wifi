# USB-Leitungen: Impedanz und Abstrahlung (Feldsimulation)

Diese Seite untersucht das USB-Paar der S3-Platine (KM217-WiFi, 2 Lagen, 1,51 mm FR4):

1. Leitungsimpedanz entlang der Bahn (single-ended und differenziell)
2. was das für USB 2.0 Full-Speed bedeutet
3. die Abstrahlung bei guter und schlechter Anpassung und bei streuendem FR4
4. als Ergänzung die Richtcharakteristik der WLAN-Antenne des ESP32-S3-WROOM-1 auf dieser Platine

Stand des Layouts: main vom 24.12.2026. Werkzeuge: eigener 2D-Feldlöser für die Querschnitte und [openEMS](https://www.openems.de) (FDTD, v0.37.0-114) für die 3D-Simulation. Die Skripte liegen in [`sim/`](sim/).

Signalpfad: J2 (Mini-USB) → U3 (TVS SRV05-4, im Signalweg) → JP1/JP2 (gebrückt 1-2) → ESP_USB± auf F.Cu (≈75 mm, 0,2 mm breit, D− mit Mäander) → R69/R70 (2,2 Ω) → U1 (ESP32-S3, IO19/IO20).

## Ergebnis

- **Die Impedanz liegt deutlich über 90 Ω.** Auf den geraden F.Cu-Strecken beträgt sie 116–140 Ω differenziell (Median 126 Ω) und 90–110 Ω single-ended. Am D−-Mäander und am 45°-Stück vor R69 steigt Zdiff bis etwa 250 Ω, im B.Cu-Stück an der TVS liegt sie bei etwa 190 Ω.
- **Für USB Full-Speed (12 Mbit/s) ist das unkritisch.** Der ESP32-S3 kann nur Full-Speed. Bei mindestens 4 ns Flankenzeit ist der rund 92 mm lange Pfad mit etwa 0,5 ns Laufzeit elektrisch kurz, Reflexionen klingen innerhalb der Flanke ab. Für High-Speed (480 Mbit/s) wäre die Führung ungeeignet, das spielt hier aber keine Rolle.
- **Abstrahlung der Platine (ohne Kabel):** In allen untersuchten Fällen liegt sie **24 bis 35 dB unter CISPR 32 Klasse B** (10 m). Am meisten strahlt nicht die fehlangepasste Leitung, sondern ein **Flanken-Ungleichgewicht zwischen D+ und D−**, weil es Gleichtakt erzeugt.
- **Anpassung** ändert die Abstrahlung nur um wenige dB, **FR4-Streuung** (εr 4,2–4,8, tanδ 0,02–0,03) um höchstens 1,7 dB.
- **WLAN-Antenne:** Auf der Platine strahlt das Modul nahezu rundum mit höchstens 4,3 dBi Richtfaktor. Schwächste Richtung in der Platinenebene ist die Modulseite (rechts, etwa −5 dBi). Die Hauptplatinen-Masse verbessert den Strahlungswirkungsgrad gegenüber dem Modul allein deutlich (Modell: etwa 48 % statt 10 %).
- **Ohne Kabel:** In der Praxis strahlt das USB-Kabel den Gleichtaktanteil weit besser ab als die Platine. Die Platinenwerte sind deshalb eine Untergrenze, kein Nachweis für das Gerät. Siehe [Grenzen und nächste Schritte](#grenzen-und-nächste-schritte).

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
- **Gitter** 0,2 mm im Leitungsbereich, sonst 0,5 mm, 25 mm Luft, PML-Rand, 2,1 Mio Zellen. Die Bahnen werden mit erzwungenem Zusammenhang und mindestens einer freien Zelle zu GND und zum Nachbarnetz gerastert. Das 45°-Paar liegt dadurch im Modell lokal etwa 0,1 mm weiter auseinander.
- **Vier Ports:** D+ und D− an J2 gegen den Steckerkörper (Referenzplatte, verbunden mit J2-Pin 5) sowie D+ und D− an U1 gegen die Modul-GND (Platte 0,4 mm über F.Cu, verbunden über Pin 1, Pin 40 und EP).
- **Bauteile** werden nachträglich eingerechnet: R69/R70 2,2 Ω in Reihe zum Treiber, TVS 3 pF je Leitung an J2, ESP32-S3-Pin 4 pF.
- **Superposition:** Je FR4-Variante vier Läufe, in jedem ein Port angeregt und die übrigen mit 50 Ω abgeschlossen. Aus S-Matrix und Fernfeld je Port lassen sich beliebige Quellen und Abschlüsse ohne neue Läufe nachrechnen.
- **FR4-Varianten:** εr 4,2 / 4,5 / 4,8 bei tanδ 0,02 sowie tanδ 0,03 bei εr 4,5.
- **Plausibilität:** Gegentakt-Abstrahlung bei 100 MHz 13 dBµV/m pro Volt in 10 m. Die Formel für eine kleine Schleife (Fläche ≈ 75 × 0,5 mm², ≈ 10 mA) ergibt 14 dBµV/m.

### Szenarien

Full-Speed-Dauerwechsel J/K (6-MHz-Rechteck, ungünstigster Fall mit Spektrallinien), 0–3,3 V, Flanken 4 ns.

| Fall | Quelle | Quellimpedanz | Abschluss Gegenseite | max. E in 10 m | Abstand zu CISPR 32 B |
|---|---|---|---|---|---|
| A | S3 | 45 + 2,2 Ω | 45 Ω/Leitung (Kabel 90 Ω diff.) | −1,6 dBµV/m bei 42 MHz | 31,6 dB |
| B | S3 | 10 + 2,2 Ω | 45 Ω/Leitung | 2,5 dBµV/m bei 42 MHz | 27,5 dB |
| C | S3 | 45 + 2,2 Ω | 150 Ω/Leitung (300 Ω diff.) | −3,7 dBµV/m bei 42 MHz | 33,7 dB |
| D | S3 | 10 + 2,2 Ω | 150 Ω/Leitung | −1,6 dBµV/m bei 54 MHz | 31,6 dB |
| E | S3, Flanken D+/D− 4,0/4,4 ns, 0,3 ns Versatz | 45 + 2,2 Ω | 45 Ω/Leitung | 5,5 dBµV/m bei 90 MHz | 24,5 dB |
| F | Host über J2 | 45 Ω | S3 hochohmig + 4 pF | −5,4 dBµV/m bei 66 MHz | 35,4 dB |

Freiraum, Maximum über alle Richtungen, Effektivwert der Spektrallinie. Bei Messung über leitendem Boden kommen bis zu 6 dB hinzu. Der Dauerwechsel ist gegenüber dem Quasi-Peak-Grenzwert konservativ.

![Szenarien gegen CISPR 32](04_szenarien_cispr.png)

### Gegentakt, Gleichtakt und FR4

![Feldstärke je Volt, DM und CM](02_transfer_dm_cm.png)

Pro Volt strahlt Gleichtakt auf dem Paar etwa 30 dB stärker als Gegentakt. Die Platine wirkt dann als kurzer Dipol. Größte Abweichung der FR4-Varianten vom Nominalwert, auf Spektrallinien bis 20 dB unter dem jeweiligen Maximum:

| Fall | εr 4,2 / tanδ 0,02 | εr 4,8 / tanδ 0,02 | εr 4,5 / tanδ 0,03 |
|---|---|---|---|
| A | 0,3 dB | 0,8 dB | 0,2 dB |
| B | 0,4 dB | 0,9 dB | 0,1 dB |
| C | 1,2 dB | 1,1 dB | 0,4 dB |
| D | 0,9 dB | 0,8 dB | 0,3 dB |
| E | 1,7 dB | 1,5 dB | 0,1 dB |
| F | 0,9 dB | 1,0 dB | 0,7 dB |

### Mixed-Mode-S-Parameter

| f | Sdd11 (J2) | Sdd21 (J2 → S3) | Scd21 (DM → CM) |
|---|---|---|---|
| 30 MHz | −28,9 dB | −0,19 dB | −53,9 dB |
| 47 MHz | −26,0 dB | −0,19 dB | −50,2 dB |
| 97 MHz | −20,4 dB | −0,22 dB | −44,8 dB |
| 487 MHz | −9,7 dB | −0,64 dB | −45,6 dB |

Bezug 100 Ω differenziell und 25 Ω Gleichtakt. Sdd11 ist gegen 100 Ω angegeben. Gegen 90 Ω wäre die Fehlanpassung etwas größer, aber ebenso unkritisch.

![S-Parameter](01_sparam_mixed.png)

### Abstrahlcharakteristik

![Orientierung und 3D-Keulen](03b_pattern_3d.png)

![Abstrahlcharakteristik](03_pattern.png)

θ = 0° über der Bestückseite (+z), φ = 0° in Platinenlängsrichtung von J2 zum Modul (+x), φ = 90° zur Steckzunge (+y, KiCad-Koordinaten). Die 3D-Bilder oben zeigen das Koordinatensystem an der Platine und die Keulen mit linearem Radius. Bis einige 100 MHz zeigen beide Moden das Bild eines Dipols längs der Platine mit Nullstellen bei φ = 0°/180°, θ = 90°. Gegentakt hat bei 100 MHz sein Maximum senkrecht zur Platine (kleine Schleife).

## 4. WLAN-Antenne des ESP32-S3-WROOM-1

### Modell

- **Antenne:** Meander-Inverted-F auf der Moduloberseite, Leiterzug nach dem Lagenbild des Moduls übernommen (Genauigkeit etwa ±0,1 mm, Leiterbreite 0,75 mm). Speisung und Kurzschluss liegen rechts, das offene Ende links. Die Antennenzone ist 6 mm tief und ragt über die Platinen-Oberkante hinaus.
- **Modul:** Träger 0,8 mm FR4 (εr 4,4, tanδ 0,015, angenommen), GND-Fläche bis zur Antennenkante, Schirmblech als leitender Quader (Gesamthöhe 3,1 mm laut Datenblatt), über Pin 1, Pin 40 und das EP mit der Platinenmasse verbunden.
- **Hauptplatine:** Kontur, GND-Füllungen beider Lagen und 449 GND-Vias aus der `.kicad_pcb`, FR4 εr 4,5, tanδ 0,02. Signalleitungen sind nicht enthalten.
- **Speisung:** 50-Ω-Port direkt am Antennenfußpunkt. Das Anpassnetz auf dem Modul ist unbekannt und fehlt deshalb.
- **Vergleich:** das Modul allein im Freiraum.
- Gitter 0,25 mm an der Antenne, sonst bis 3 mm, 0,5 Mio. Zellen, etwa 3 min je Lauf.

### Fußpunkt

![S11 und Fußpunktimpedanz](07_antenne_s11.png)

Am 50-Ω-Port liegt das Reflexionsminimum im Modell bei etwa 2,74 GHz. Um 2,45 GHz hat der Fußpunkt eine Parallelresonanz und ist hochohmig (bei 2,44 GHz etwa 230 + j120 Ω). Das passt zu einem Modul, das die Anpassung über ein eigenes Netzwerk herstellt. Teils kommt die Verschiebung auch vom angenommenen Modulträger. Die Wirkungsgrade unten gelten deshalb für die angenommene Leistung am Fußpunkt (Strahlungswirkungsgrad), nicht für den Gewinn im Betrieb.

### Richtcharakteristik bei 2,442 GHz

![Schnitte](08_antenne_schnitte.png)

![3D-Keule](08b_antenne_3d.png)

| | auf KM271-Platine | Modul allein |
|---|---|---|
| max. Richtfaktor | 4,3 dBi (Richtung Lötseite, nach links) | 3,7 dBi |
| Strahlungswirkungsgrad (Modell) | 47–49 % | 10–11 % |
| max. Gewinn bezogen auf die angenommene Leistung | 1,2 dBi | −6,1 dBi |

- **In der Platinenebene** strahlt die Platine am stärksten zur Unterkante bzw. Steckzunge und nach links unten (+2 bis +3 dBi). Am schwächsten ist die Richtung zur Modulseite nach rechts mit etwa −5 dBi. Zur Antennenkante nach oben liegt sie bei etwa −1 dBi.
- **Senkrecht zur Platine** ist das Diagramm zur Bestück- wie zur Lötseite gut gefüllt. Es gibt keine tiefen Nullstellen, nur Einbrüche von 6–10 dB in wenigen Richtungen.
- **Die Platinenmasse wirkt als Gegengewicht.** Ohne sie fließen die Antennenströme nur über die kleine Modulmasse, und der Strahlungswirkungsgrad bricht im Modell auf etwa ein Fünftel ein. Die über die Kante ragende Antenne und die durchgehende GND-Fläche dahinter sind deshalb richtig gewählt.
- **FR4-Streuung der Hauptplatine** verschiebt das Reflexionsminimum zwischen 2,71 GHz (εr 4,8) und 2,78 GHz (εr 4,2). Das Diagramm ändert sich nur in den Einbrüchen um einige dB. Der höchste Richtfaktor liegt zwischen 4,0 und 4,7 dBi, der Strahlungswirkungsgrad zwischen 37 und 51 %. Die dünnen Linien in den Diagrammen zeigen die Varianten.

| Platine | Minimum S11 | max. Richtfaktor | Strahlungswirkungsgrad 2,412 / 2,442 / 2,472 GHz |
|---|---|---|---|
| εr 4,5 / tanδ 0,02 (nominal) | 2,735 GHz | 4,3 dBi | 48 / 49 / 47 % |
| εr 4,2 / tanδ 0,02 | 2,78 GHz | 4,0 dBi | 48 / 50 / 51 % |
| εr 4,8 / tanδ 0,02 | 2,71 GHz | 4,7 dBi | 47 / 43 / 37 % |
| εr 4,5 / tanδ 0,03 | 2,735 GHz | 4,4 dBi | 46 / 45 / 43 % |

- **Einbausituation:** Die Logamatic, Gehäuse und Kabel sind nicht modelliert. Metallteile in wenigen Zentimetern Abstand verändern das Diagramm stärker als jede der hier untersuchten Platinendetails.

## Befunde fürs Layout

1. **Symmetrie vor Impedanz:** Gleiche Länge und gleiche Umgebung für D+ und D− senken die Abstrahlung mehr als eine 90-Ω-Führung.
2. **GND-Insel unter U1 (B.Cu, x 146–149, y 99–110):** Ein erster Modellansatz mit Port-Bezug auf diese Fläche ergab −4 dB Kopplung zwischen D+ und D−, weil die Insel nur über wenige Vias angebunden ist. Für USB ist das unkritisch, weil der S3 sich auf die Modul-GND bezieht. Für andere Signale am Modulrand würde ein weiteres GND-Via helfen.
3. **Schirm über R60 (22 Ω):** Bei HF ist der Kabelschirm damit nicht fest an GND. Ein Kondensator parallel zu R60 (z. B. 10 nF) würde Gleichtakt auf dem Schirm ableiten. Das ist nicht simuliert, sondern eine Folgerung aus dem Gleichtakt-Ergebnis.

## Grenzen und nächste Schritte

- **Kabel fehlt:** Als nächster Schritt gehört ein 0,5–1 m langer USB-Schirm an J2 (über R60) ins Modell, damit die Gleichtaktströme auf dem Kabel sichtbar werden. Das kostet etwa die 2- bis 3-fache Rechenzeit.
- **Gegenprobe am Prototyp:** Nahfeldsonde und Spektrumanalysator (z. B. tinySA) am Paar sowie eine Stromzange am Kabel.
- **Andere Netze:** Übersprechen auf den parallel laufenden Bus und die Abstrahlung von Buck-Schaltknoten und SPI sind nicht enthalten.

## Reproduzieren

openEMS mit Python-Anbindung installieren (Build-Rezept: [sim/BUILD.md](sim/BUILD.md)), dann aus dem Repo-Wurzelverzeichnis:

```bash
# 3D: vier Läufe je FR4-Variante (je ca. 10–13 min auf 4 Kernen)
DOC/EMV-USB/sim/runall.sh $PWD/KM217-WiFi/KM217-WiFi.kicad_pcb $PWD/build/emv-usb 4.5_0.02 4.2_0.02 4.8_0.02 4.5_0.03
python DOC/EMV-USB/sim/analyze_usb.py build/emv-usb build/emv-usb-out
# 2D: Leitungsimpedanz (ca. 1 min)
python DOC/EMV-USB/sim/zline.py KM217-WiFi/KM217-WiFi.kicad_pcb build/emv-usb-out
python DOC/EMV-USB/sim/plot_zline.py build/emv-usb-out/zline.pkl build/emv-usb/e4.5_t0.02_p1/geom.pkl build/emv-usb-out
# WLAN-Antenne: Platine und Modul allein (je ca. 1–3 min)
python DOC/EMV-USB/sim/antenna.py KM217-WiFi/KM217-WiFi.kicad_pcb build/ant-board
python DOC/EMV-USB/sim/antenna.py KM217-WiFi/KM217-WiFi.kicad_pcb build/ant-free --free
for v in "4.2 0.02" "4.8 0.02" "4.5 0.03"; do set -- $v; python DOC/EMV-USB/sim/antenna.py KM217-WiFi/KM217-WiFi.kicad_pcb build/ant-e$1_t$2 --eps $1 --tand $2; done
python DOC/EMV-USB/sim/plot_antenna.py build/ant-board build/ant-free build/emv-usb-out build/ant-e4.2_t0.02 build/ant-e4.8_t0.02 build/ant-e4.5_t0.03
```

Allgemein verwendbar sind `pcbgeo.py` (liest `.kicad_pcb` ohne KiCad), `raster.py`, `model.py`, `post.py` und `zline.py`. Projektspezifisch sind `km271_usb.py` (Netze, Brücken, Ports, Referenzplatten) und `analyze_usb.py` (Szenarien).
