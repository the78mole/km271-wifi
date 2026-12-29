# Lichtsensor an J6: Alarmlampe eines Leckwarngeräts erkennen

Stand: 2026-12-29. Gilt für das KM271-WiFi ab 0.0.6. Schaltbild: [`schematic.py`](schematic.py).

> **Nicht getestet.** Diese Anleitung ist aus Schaltplan, Datenblattwerten, einer Überschlagsrechnung und dem Quelltext der Firmware abgeleitet. Ich habe die Schaltung nicht selbst aufgebaut. Nachbau auf eigene Verantwortung.

> **Leckwarngerät nicht öffnen und nicht verändern.** Es ist eine Sicherheitseinrichtung, und eine Glimmlampe liegt an Netzspannung. Der Sensor wird nur von außen vor die Lampe gesetzt. Die Meldung über das KM271-WiFi ist ein Zusatz und ersetzt den Alarm am Gerät nicht.

## Ergebnis in Kürze

- Ein LDR, Fototransistor oder eine Fotodiode kommt zwischen **J6 Pin 4 (CH6)** und **J6 Pin 3 (GND)**.
- Auf der Platine ändert sich **ein Bauteil**: R51 von 1 kΩ auf 100 kΩ bis 1 MΩ.
- Die dewenni-Firmware v6.2.1 kann den Eingang nur als **Ölzähler** auswerten. Sie zählt erst, wenn die Lampe **wieder ausgeht**. Für einen Alarm beim Einschalten der Lampe ist eine Erweiterung der Firmware oder ESPHome nötig.

## Schaltung

![Schaltbild](schaltbild_lichtsensor.png)

Bei Licht zieht der Sensor den Eingang nach unten: **Lampe an = Low, Lampe aus = High**. C17 glättet das 100-Hz-Flackern der Glimmlampe.

| J6 | Signal | Anschluss |
|---|---|---|
| Pin 4 | CH6 | LDR (beliebig), Kollektor des Fototransistors oder Kathode der Fotodiode |
| Pin 3 | GND | LDR (beliebig), Emitter des Fototransistors oder Anode der Fotodiode |

J6 ist je nach Bestellung nicht bestückt. Dann die Klemme (WAGO 2086-1208) oder zwei Drähte einlöten.

## Bestückung ändern

R51 sitzt auf der Unterseite, Bauform 0603. Die Lage zeigt die interaktive Stückliste, z. B. für [0.0.6](https://the78mole.github.io/km271-wifi/hardware/ibom/ibom-0.0.6.html) oder [v2.1.3](https://the78mole.github.io/km271-wifi/hardware/ibom/ibom-v2.1.3.html).

| Sensor | R51 | Low (Lampe erkannt) ab etwa | Hinweis |
|---|---|---|---|
| **LDR**, z. B. GL5528 | 100 kΩ | R_LDR < 33 kΩ | Empfehlung für den Anfang: keine Polung, für orangerotes Licht empfindlich, träge gegen Flackern |
| **Fototransistor**, z. B. SFH 309 | 220 kΩ | 30…40 µA Spitze | klares Gehäuse nehmen. Typen mit Tageslichtfilter (SFH 309 FA) sehen die Lampe kaum |
| **Fotodiode**, z. B. BPW34 | 1 MΩ | 10 µA Spitze | in Sperrrichtung anschließen, kleinster Strom, daher am empfindlichsten für Störungen auf der Leitung |

Warum nicht 1 kΩ: Für ein sicheres Low (unter 0,8 V) müsste der Sensor etwa 2,5 mA ziehen. Das schafft er vor einer Glimmlampe nicht.

Unverändert bleiben R8 (0 Ω), R57 (0 Ω) und C17 (100 nF). R15 bleibt unbestückt. CH6 ist auf allen geprüften Ständen (0.0.6 bis 0.1.0, v1.0.3, v1.0.9, v1.0.12, v2.1.3) gleich beschaltet, nur der GPIO unterscheidet sich:

| Platine | GPIO für CH6 |
|---|---|
| 0.0.6 bis v1.0.3 (ESP32) | **34** |
| ab v1.0.9 (ESP32-S3) | **7** |

**Moderne Leckwarngeräte mit potentialfreiem Kontakt:** Kontakt direkt zwischen Pin 4 und Pin 3 anschließen, R51 bleibt bei 1 kΩ. Ein Schließer verhält sich wie „Lampe an“.

## Montage und Test

1. Sensor direkt vor die Lampe setzen und gegen Raumlicht abdecken, z. B. mit einem Stück schwarzem Schrumpfschlauch.
2. Leitung kurz halten, zwei verdrillte Adern, nicht parallel zu Netzleitungen.
3. Spannung zwischen J6 Pin 4 und Pin 3 messen: **Lampe aus über 2,5 V, Lampe an unter 0,8 V**. Die Lampe lässt sich mit der Prüftaste des Leckwarngeräts einschalten, falls es eine hat.
4. Reicht der Abstand nicht: Sensor näher an die Lampe, besser abdunkeln oder R51 anpassen. Bei zu hoher Spannung mit Licht hilft ein größerer Wert, bei zu niedriger Spannung im Dunkeln ein kleinerer.

## Konfiguration in der dewenni-Firmware

Stand v6.2.1. Die Firmware hat keinen allgemeinen Alarmeingang, nur den Hardware-Ölzähler. Er ist aktiv Low und passt damit zur Schaltung. Das geht nur, wenn kein echter Ölzähler angeschlossen ist.

1. **Einstellungen → Gerät → GPIO-Zuweisung:** zuerst das Preset der Platine übernehmen (es schaltet die Ölzähler-GPIOs ab), danach **Impuls-Ölzähler** auf `34` setzen, bei Platinen mit ESP32-S3 auf `7`. **LED-Ölzähler** bleibt auf `-1`.
2. **Einstellungen → Gerät → Ölzähler:** **Ölzähler Hardware** einschalten, **Impulse pro Liter** `1`, **Entprellzeit** `1000` ms.
3. Neu starten.

Jeder abgeschlossene Alarm erhöht den Zähler dann um 1 Liter. Per MQTT steht er unter `<basis>/oilcounter` in Hundertsteln Liter, also `100` je Alarm. Home Assistant legt ihn über MQTT Discovery als Sensor an, eine Automation kann auf die Änderung reagieren.

**Einschränkungen:**

- Gezählt wird erst, wenn die Lampe mindestens 1 s an war und danach 1 s aus ist. **Solange der Alarm ansteht, kommt keine Meldung.**
- Ist die Lampe beim Start des ESP schon an, wird dieser Alarm nicht gezählt.
- Die Firmware verschickt für den Ölzähler keine Pushover-Nachricht.

Damit eignet sich der Ölzähler zum Ausprobieren der Hardware, aber nicht als Alarm. Dafür müsste die Firmware um einen Alarmeingang erweitert werden (GPIO, Polarität, Entprellzeit, Meldung per MQTT und Pushover).

## Alternative: ESPHome

Mit [ESPHome](https://github.com/the78mole/ESPhome-KM271-WiFi) statt der dewenni-Firmware ist der Zustand sofort sichtbar. In die vorhandene Liste `binary_sensor:` kommt:

```yaml
  - platform: gpio
    name: "Leckwarnung Öltank"
    device_class: problem
    pin:
      number: GPIO34   # ESP32-S3: GPIO7
      inverted: true
    filters:
      - delayed_on: 1s
      - delayed_off: 1s
```

## Grundlagen der Werte

- Schwellen des ESP32: Low unter 0,25 × 3,3 V ≈ 0,8 V, High über 0,75 × 3,3 V ≈ 2,5 V.
- Die Spitzenströme gelten für eine Glimmlampe, die in jeder Halbwelle etwa 60 % der Zeit leuchtet (Annahme), gerechnet mit C17 = 100 nF.
- Wie viel Strom ein Sensor vor der konkreten Lampe liefert, hängt von Helligkeit und Abstand ab. Das zeigt nur die Messung aus Schritt 3.
