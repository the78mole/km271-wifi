---
title: "KM271-WiFi Schnellstart-Anleitung"
author: "Daniel (the78mole) Glaser"
---

# KM271-WiFi Schnellstart

Dies ist eine kurze Anleitung zur Inbetriebnahme des KM271-WiFi-Moduls. Sie beschreibt das aktuelle Board mit **ESP32-S3** (v2.0). Hat dein Board noch den klassischen ESP32-WROOM-32 (bis v1.x), lies die Hinweise im [letzten Kapitel](#ältere-boards-esp32-wroom-32).

![KM271-WiFi v2.0 (Rendering aus dem KiCad-Layout)](../IMG/KM271-WiFi-v2-top.jpg)

## Was ist auf dem Board

Von links nach rechts auf der Oberseite:

- **J2 (USB):** USB-Mini-B-Buchse für Versorgung und zum Flashen
- **J5 (EXHTS):** Anschluss für den Abgastemperaturfühler (Option, der Gegenstecker liegt bei)
- **J6 (ASENS):** Federklemme für Sensoren, z. B. OneWire, Ölzähler, NTC (Option)
- **J4 (DEBUG):** serieller Debug-Anschluss (nicht bestückt, zum Flashen nicht nötig)
- **J7:** Erweiterungsstecker, z. B. für die Ethernet-Erweiterung
- **BOOT / RESET:** Taster, nur in Sonderfällen nötig (siehe unten)
- **D1–D4:** Status-LEDs (grün WLAN, grün Heartbeat, gelb Log-Modus, rot)

Je nach Bestellung sind J5 und J6 nicht bestückt. Die Ethernet-Erweiterung ist ein separates Modul, das auf J7 gesteckt wird.

**Am Board ist nichts einzustellen.** Es wird aus der Buderus-Steuerung und/oder über USB versorgt, auch gleichzeitig. Dioden wählen die Quelle automatisch. Einen Jumper zur Wahl der Versorgung gibt es nicht mehr.

**Ethernet-Erweiterung:** Sie nutzt die I2C-Datenleitung von J7 als Reset-Signal. I2C-Geräte an J7 und die Ethernet-Erweiterung lassen sich nicht gleichzeitig betreiben.

## Einbau

Wenn du Ethernet nutzen möchtest, ist jetzt der richtige Zeitpunkt, die Ethernet-Erweiterung aufzustecken.

1. Schalte die Buderus-Steuerung aus
2. Entferne die beiden Schrauben des Gehäuses und hebe es vorsichtig an
3. Biege die über dem KM271-Steckplatz verlaufenden Kabel etwas nach oben, sodass das Modul seitlich eingeschoben werden kann
4. Richte das Modul in den Führungsschienen des KM271-Steckplatzes aus und schiebe es nach unten
5. Drücke das Modul vorsichtig in den Steckplatz. Es rastet mit einer kleinen Lasche in die rechteckige Öffnung der Platine ein. Zum Entfernen entriegelst du die Lasche mit einem Schraubendreher
6. Schließe ggf. weitere Sensoren an: Abgastemperaturfühler (J5), Ölzähler, OneWire usw. (J6)
7. Setze das Gehäuse der Buderus-Steuerung wieder auf
8. Schalte die Steuerung wieder ein

Auf dem Display der Buderus-Steuerung sollte nun ein neuer Eintrag `ABGAS` oder `EXHAUST` erscheinen. Falls nicht, nutze das Drehrad zur Navigation. Ist ein Abgastemperaturfühler angeschlossen, wird dessen aktuelle Temperatur angezeigt. Falls nicht, steht dort `---`, das ist völlig in Ordnung.

## Ersteinrichtung

Nimm dein Smartphone oder einen PC und suche das WLAN des Boards. Sein Name hängt von der Firmware ab:

| Firmware | WLAN-Name | Passwort | Adresse |
|----------|-----------|----------|---------|
| dewenni (MQTT, WebUI) | `ESP-Buderus-km271` | keins | http://192.168.4.1 |
| ESPhome | `Fallback Hotspot` | `Z8zfajgxVvNw` | http://192.168.4.1 |

Es kann eine Minute dauern, bis das WLAN erscheint. Android fragt nach 10–20 Sekunden, ob du verbunden bleiben möchtest (es gibt kein Internet), bestätige mit `Ja`. Öffne dann die Adresse im Browser und mach mit dem Kapitel zu deiner Firmware weiter.

### Firmware von dewenni (MQTT / WebUI)

Die Einrichtungsseite fragt nach einem Login: Benutzer `admin`, Passwort `km271-2026!` (Wiederherstellungs-Login des Setup-Modus, unabhängig von deinem späteren WebUI-Passwort).

1. Trage deine WLAN- bzw. Ethernet-Einstellungen ein.
2. Wähle unter **Einstellungen → Gerät → GPIO** das Board-Preset **„KM271-WiFi v2.0 (ESP32-S3)“**. Es setzt den Logamatic-UART (RX 18, TX 17) und die LEDs.
3. Wenn du die Ethernet-Erweiterung nutzt, prüfe die W5500-Pins (beim ESP32-S3 sind das die Vorgaben einer frischen Konfiguration):

| W5500 | GPIO | Pin (J7) |
|-------|------|----------|
| VCC | | J7.2 (3,3 V) |
| GND | | J7.10 |
| SCLK | 12 | J7.9 |
| MOSI | 11 | J7.7 |
| MISO | 13 | J7.5 |
| CS | 10 | J7.3 |
| INT | 14 | J7.8 |
| RST | 16 | J7.6 |

Die Option „Level-Shifter aktivieren“ bleibt aus, dieses Board hat keinen Level-Shifter. Alle weiteren Einstellungen kannst du nach dem Neustart vornehmen. Dokumentation der Firmware:

https://github.com/dewenni/ESP_Buderus_KM271

[![QR](https://api.qrserver.com/v1/create-qr-code/?data=https%3A%2F%2Fgithub.com%2Fdewenni%2FESP_Buderus_KM271&size=150x150)](https://github.com/dewenni/ESP_Buderus_KM271)

### ESPhome

Du solltest nun die Seite des Fallback-Hotspots sehen:

<img src="../IMG/esphome-fallback-page.png" alt="Fallback-Hotspot-Seite" width="220"/>

Wähle dein WLAN und gib das Passwort ein. Wenn du versehentlich das falsche WLAN gewählt hast, ist das Board danach schwer zu erreichen. Deaktiviere dann dieses WLAN, oder nimm das Modul aus der Buderus-Steuerung, geh aus dem Empfangsbereich dieses WLANs und versorge es über USB. Danach kannst du die Einrichtung erneut starten.

Nach der Einrichtung erscheint das Board im ESPhome-Addon von Home Assistant. Das Gerät und seine Sensoren findest du unter **Einstellungen → Geräte & Dienste → ESPhome**.

Der ESP32-S3 braucht eine ESPhome-Konfiguration für den S3 mit den neuen Pins. Die wichtigsten Unterschiede zur Konfiguration der älteren Boards:

```yaml
esp32:
  board: esp32-s3-devkitc-1
uart:
  tx_pin: GPIO17
  rx_pin: GPIO18
  baud_rate: 2400
status_led:
  pin:
    number: GPIO21
    inverted: true
```

Alle weiteren Pins (LEDs, Taster, OneWire, Analogeingänge, 5-V-Überwachung an GPIO4) stehen in der Hardware-Beschreibung. Weitere Informationen:

https://github.com/the78mole/ESPhome-KM271-WiFi

[![QR](https://api.qrserver.com/v1/create-qr-code/?data=https%3A%2F%2Fgithub.com%2Fthe78mole%2FESPhome-KM271-WiFi&size=150x150)](https://github.com/the78mole/ESPhome-KM271-WiFi)

## Flashen über USB

Der ESP32-S3 hat USB eingebaut. Du kannst jede Firmware direkt über die USB-Buchse flashen, ohne Adapter:

1. Verbinde das Board mit einem USB-Mini-B-Kabel mit deinem PC. Es kann dabei in der Buderus-Steuerung stecken bleiben oder nur über USB versorgt werden.
2. Ein Treiber ist nicht nötig (Windows 10/11, Linux, macOS). Das Board meldet sich als serielle Schnittstelle „USB JTAG/serial debug unit“ (Linux: `/dev/ttyACM0`).
3. Flashe die Firmware:
   - **dewenni:** Schreibe `buderus_km271_esp32s3_flash_<Version>.bin` aus den [Releases](https://github.com/dewenni/ESP_Buderus_KM271/releases) an Adresse **0x0**, z. B. mit dem [Web-Flasher von Espressif](https://espressif.github.io/esptool-js/) (Chrome/Edge) oder `esptool.py`. Spätere Updates laufen über die WebUI mit `buderus_km271_esp32s3_update_<Version>.bin`.
   - **ESPhome:** über das ESPhome-Dashboard, [ESPHome Web](https://web.esphome.io/) oder `esptool.py`.

Die Werkzeuge setzen das Board selbst in den Bootloader. Klappt das nicht (z. B. weil die laufende Firmware hängt), halte **BOOT** gedrückt, drücke kurz **RESET**, lass dann BOOT los und versuche es erneut.

<div style="page-break-after: always"></div>

## Ältere Boards (ESP32-WROOM-32)

Boards bis v1.x unterscheiden sich in diesen Punkten:

- **Versorgung:** Ist der Power-Select-Header J3 bestückt, müssen für die Versorgung aus der Buderus-Steuerung der mittlere und der untere Jumper gesteckt sein. Für USB-Versorgung setzt du den unteren Jumper nach oben um. Den mittleren Jumper entfernst du nur, wenn du selbst 3,3 V einspeist.
- **Flashen:** Diese Boards haben keinen USB-Seriell-Wandler. Sie werden über J4 (DEBUG) mit einem externen USB-Seriell-Adapter wie dem ESP-PROG geflasht.
- **dewenni-Preset:** „KM271-WiFi v0.0.6–1.x“ (RX 4, TX 2).
- **Ethernet-Erweiterung:** SCLK 18, MOSI 23, MISO 19, CS 15, INT 14, RST 13. Bei bestücktem Level-Shifter „Level-Shifter aktivieren“ mit GPIO 12 einschalten.
- **ESPhome:** Die vorhandene Konfiguration `buderus-km271_en.yaml` (Board `esp32dev`) passt für diese Boards.

Details stehen in der Hardware-Beschreibung.

---

Neuigkeiten zum KM271-WiFi gibt es, wenn du mir auf [Ko-fi](https://ko-fi.com/the78mole) folgst. Für Unterstützung kannst du meinem Matrix-Kanal beitreten:
https://matrix.to/#/#molesblog:matrix.org

---

**Viel Spaß mit deinem Ölbrenner, bis ihn die Wärmepumpe in Rente schickt!**
