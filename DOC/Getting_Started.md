---
title: "KM271-WiFi Quick Start Guide"
author: "Daniel (the78mole) Glaser"
---

# KM271-WiFi Quick Start

This is a short guide for commissioning the KM271-WiFi module. It describes the current board with the **ESP32-S3** (v2.0). If your board still has the classic ESP32-WROOM-32 (up to v1.x), read the notes in the [last chapter](#older-boards-esp32-wroom-32).

![KM271-WiFi v2.0 (render from the KiCad layout)](../IMG/KM271-WiFi-v2-top.jpg)

## What is on the board

From left to right on the top side:

- **J2 (USB):** USB Mini-B socket for power and for flashing
- **J5 (EXHTS):** connector for the exhaust temperature sensor (option, the mating plug is included)
- **J6 (ASENS):** push-in terminal for sensors, e.g. OneWire, oil counter, NTC (option)
- **J4 (DEBUG):** serial debug header (not populated, not needed for flashing)
- **J7:** extension header, e.g. for the Ethernet extension
- **BOOT / RESET:** buttons, only needed in special cases (see below)
- **D1–D4:** status LEDs (green WiFi, green heartbeat, yellow log mode, red)

Depending on your order, J5 and J6 may not be populated. The Ethernet extension is a separate module that plugs onto J7.

**There is nothing to configure on the board.** It is powered from the Buderus control unit and/or USB, also at the same time. Diodes select the source automatically. There is no power select jumper anymore.

**Ethernet extension:** It uses the I2C data line of J7 as its reset signal. I2C devices on J7 and the Ethernet extension cannot be used together.

## Installation

If you plan to use Ethernet, now is the right time to attach the Ethernet extension.

1. Power off the Buderus control unit
2. Remove the two screws of the housing and lift it carefully
3. Slightly bend the cables above the KM271 slot upward so the module can be inserted from the side
4. Align the module with the guide rails of the KM271 slot and slide it down
5. Gently press the module into the slot. It clicks into place with a small tab in the rectangular opening of the board. To remove it again, release the tab with a screwdriver
6. Connect additional sensors if needed: exhaust temperature sensor (J5), oil counter, OneWire etc. (J6)
7. Reattach the housing of the Buderus control unit
8. Power the unit back on

The display of the Buderus control unit should now show a new entry `ABGAS` or `EXHAUST`. If not, use the rotary knob to navigate. If an exhaust temperature sensor is connected, its current temperature is shown. If not, it shows `---`, which is perfectly fine.

## First Setup

Take your smartphone or PC and look for the WiFi network of the board. Its name depends on the firmware:

| Firmware | WiFi name | Password | Address |
|----------|-----------|----------|---------|
| dewenni (MQTT, WebUI) | `ESP-Buderus-km271` | none | http://192.168.4.1 |
| ESPhome | `Fallback Hotspot` | `Z8zfajgxVvNw` | http://192.168.4.1 |

It can take a minute until the network shows up. On Android, the phone may ask after 10–20 seconds whether you want to stay connected (there is no internet), confirm with `Yes`. Then open the address in your browser and continue with the chapter for your firmware.

### dewenni's firmware (MQTT / WebUI)

The setup page asks for a login: user `admin`, password `km271-2026!` (recovery login of the setup mode, independent of your later WebUI password).

1. Enter your WiFi or Ethernet settings.
2. Under **Settings → Device → GPIO**, select the board preset **"KM271-WiFi v2.0 (ESP32-S3)"**. It sets the Logamatic UART (RX 18, TX 17) and the LEDs.
3. If you use the Ethernet extension, check the W5500 pins (they are the defaults of a fresh configuration on the ESP32-S3):

| W5500 | GPIO | Pin (J7) |
|-------|------|----------|
| VCC | | J7.2 (3.3 V) |
| GND | | J7.10 |
| SCLK | 12 | J7.9 |
| MOSI | 11 | J7.7 |
| MISO | 13 | J7.5 |
| CS | 10 | J7.3 |
| INT | 14 | J7.8 |
| RST | 16 | J7.6 |

The option "Enable level shifter" stays off, this board has no level shifter. All other settings can be made after the restart. Documentation of the firmware:

https://github.com/dewenni/ESP_Buderus_KM271

[![QR](https://api.qrserver.com/v1/create-qr-code/?data=https%3A%2F%2Fgithub.com%2Fdewenni%2FESP_Buderus_KM271&size=150x150)](https://github.com/dewenni/ESP_Buderus_KM271)

### ESPhome

You should now see the page of the fallback hotspot:

<img src="../IMG/esphome-fallback-page.png" alt="Fallback hotspot page" width="220"/>

Select your WiFi and enter the password. If you accidentally choose the wrong network, it is difficult to reach the board again. In that case, disable that network, or take the module out of the Buderus unit, move out of range of that WiFi and power it via USB. Then restart the setup.

After setup, the board appears in the ESPhome add-on of Home Assistant. You find the device and its sensors under **Settings → Devices & Services → ESPhome**.

The ESP32-S3 needs an ESPhome configuration for the S3 with the new pins. The most important differences to the configuration of the older boards:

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

All other pins (LEDs, buttons, OneWire, analog inputs, 5 V monitor on GPIO4) are listed in the hardware description. More information:

https://github.com/the78mole/ESPhome-KM271-WiFi

[![QR](https://api.qrserver.com/v1/create-qr-code/?data=https%3A%2F%2Fgithub.com%2Fthe78mole%2FESPhome-KM271-WiFi&size=150x150)](https://github.com/the78mole/ESPhome-KM271-WiFi)

## Flashing via USB

The ESP32-S3 has USB built in. You can flash any firmware directly over the USB socket, no adapter needed:

1. Connect the board to your PC with a USB Mini-B cable. It can stay in the Buderus control unit or be powered by USB alone.
2. No driver is needed (Windows 10/11, Linux, macOS). The board shows up as a serial port "USB JTAG/serial debug unit" (Linux: `/dev/ttyACM0`).
3. Flash the firmware:
   - **dewenni:** write `buderus_km271_esp32s3_flash_<version>.bin` from the [releases](https://github.com/dewenni/ESP_Buderus_KM271/releases) to address **0x0**, e.g. with the [Espressif web flasher](https://espressif.github.io/esptool-js/) (Chrome/Edge) or `esptool.py`. Later updates go through the WebUI with `buderus_km271_esp32s3_update_<version>.bin`.
   - **ESPhome:** use the ESPhome dashboard, [ESPHome Web](https://web.esphome.io/) or `esptool.py`.

The tools reset the board into the bootloader automatically. If that does not work (e.g. because the running firmware hangs), hold **BOOT**, press and release **RESET**, then release BOOT and try again.

<div style="page-break-after: always"></div>

## Older boards (ESP32-WROOM-32)

Boards up to v1.x differ in these points:

- **Power:** If the power select header J3 is populated, the middle and the bottom jumper must be set for supply from the Buderus control unit. For USB supply, move the bottom jumper up. Remove the middle jumper only if you supply 3.3 V yourself.
- **Flashing:** These boards have no USB-serial converter. They are flashed via J4 (DEBUG) with an external USB-serial adapter such as an ESP-PROG.
- **dewenni preset:** "KM271-WiFi v0.0.6–1.x" (RX 4, TX 2).
- **Ethernet extension:** SCLK 18, MOSI 23, MISO 19, CS 15, INT 14, RST 13. With the level shifter populated, turn on "Enable level shifter" with GPIO 12.
- **ESPhome:** the existing configuration `buderus-km271_en.yaml` (board `esp32dev`) fits these boards.

Details are in the hardware description.

---

For news about the KM271-WiFi, follow me on [Ko-fi](https://ko-fi.com/the78mole). For support, join my Matrix channel:
https://matrix.to/#/#molesblog:matrix.org

---

**Enjoy your oil burner, until the heat pump sends it into retirement!**
