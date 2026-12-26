---
title: "KM271-WiFi Hardware Description"
author: "Daniel (the78mole) Glaser"
---

# KM271-WiFi Hardware Description

This document describes the current KM271-WiFi hardware (revision v2.0, **ESP32-S3**). Older boards with the classic ESP32-WROOM-32 (v0.0.x up to v1.x) are summarised in the [last chapter](#older-boards-esp32-wroom-32).

First of all, KM271 and KM217 are the same thing. The KM271 is the original RS232 extension from Buderus. I had a typo in the early beginning, and many file names still carry "KM217". Changing that everywhere would be a nightmare, so just call it whatever you like :-)

![KM271-WiFi v2.0, top side (render from the KiCad layout)](../IMG/KM271-WiFi-v2-top.jpg)

![KM271-WiFi v2.0, bottom side (render from the KiCad layout)](../IMG/KM271-WiFi-v2-bottom.jpg)

## Overview

| Function | Part | Note |
|----------|------|------|
| Microcontroller | U1 ESP32-S3-WROOM-1-N8R2 | 8 MB flash, 2 MB PSRAM, PCB antenna |
| 3.3 V supply | U8 TPS62162 step-down converter, L1 2.2 µH | 1 A, fixed 3.3 V |
| 5 V input | D8/D9 Schottky diode OR (1N5819WS) | Buderus 5 V and USB at the same time |
| Buderus interface | J1 edge connector, U4/U5 SN74LV1T34 | 5 V ↔ 3.3 V level translation, 2400 Bd |
| USB | J2 USB Mini-B, U3 SRV05-4 ESD protection | native USB of the ESP32-S3 (default) or CP2102N (option) |
| Buttons | SW3 BOOT, SW4 RESET (populated), SW1/SW2 USER (option) | |
| LEDs | D1–D4 (green, green, yellow, red) | active low |
| Exhaust temperature | J5 (option) | input is passed through to the Logamatic |
| Sensor terminal | J6 WAGO 2086-1208 (option) | 3 analog inputs, OneWire, 3.3 V, 5 V |
| Extension header | J7 2×5 pin, 2.54 mm | SPI, I2C, interrupt, 3.3 V, 5 V |
| Debug header | J4 2×3 pin (option) | UART0, EN, IO0 |

Parts marked "option" are not populated by default. Through-hole parts (J4, J5, J6) are ordering options that I solder in or add to the package.

## Preparation and Installation

After unpacking the module, break off the two handling edges of the PCB (if still attached). They are left-overs from manufacturing and protect the board edges during transport. Smooth sharp edges with a nail file. If the edge connector has a protective foil, remove it.

There are no jumpers to set: the board is powered from the Buderus control unit and/or USB. Insert the card into the KM271 slot of your Logamatic as described in the Getting Started guide (PDF in every release, or [online](https://github.com/the78mole/km271-wifi/blob/main/DOC/Getting_Started.md)).

<div style="page-break-after: always"></div>

## ESP32-S3 Pin Assignment

| GPIO | Net | Function |
|------|-----|----------|
| IO0 | ESP_IO0 | BOOT button SW3, J4.2, auto-reset Q2 (CP2102N option) |
| EN | ESP_EN | RESET button SW4, J4.3, 10 kΩ pull-up R29, 1 µF C30 |
| IO2 | I2C_EXT_EN | not connected anymore (free, was the level shifter enable) |
| IO4 | ADC1_CH3 | 5 V monitor (divider R5 100 kΩ / R12 47 kΩ) |
| IO5 | VDRV | can drive the sensor pull-ups via R53 (DNP), see J6 |
| IO6 | ADC1_CH5 | J6.6 |
| IO7 | ADC1_CH6 | J6.4 |
| IO8 | ADC1_CH7 | J6.2 (oil counter input) |
| IO9 | SCL | I2C clock, J7.4 |
| IO10 | nCS | SPI chip select, J7.3 |
| IO11 | MOSI | SPI MOSI, J7.7 |
| IO12 | SCLK | SPI clock, J7.9 |
| IO13 | MISO | SPI MISO, J7.5 |
| IO14 | nINT | interrupt input, J7.8 |
| IO15 | OW | OneWire, J6.8 |
| IO16 | SDA | I2C data, J7.6 (also W5500 reset of the Ethernet extension) |
| IO17 | U1TX | to Logamatic (via U5) |
| IO18 | U1RX | from Logamatic (via U4) |
| IO19/IO20 | USB D−/D+ | native USB via R70/R69 (22 Ω) |
| IO21 | LED D1 | green, WiFi status |
| IO38 | LED D2 | green, heartbeat |
| IO39 | LED D3 | yellow, log mode |
| IO40 | LED D4 | red, free (e.g. oil counter) |
| IO41 | USER1 | button SW2 (option) |
| IO42 | USER2 | button SW1 (option) |
| IO43/IO44 | TXD0/RXD0 | UART0, J4 and CP2102N option (R76/R77 220 Ω) |

IO1, IO3, IO35–IO37 and IO45–IO48 are not connected. IO35–IO37 are used internally by modules with octal PSRAM, IO3, IO45 and IO46 are strapping pins. The LEDs are connected to +3.3 V and switch on when the GPIO is driven low.

[dewenni's firmware](https://github.com/dewenni/ESP_Buderus_KM271) (v6.1 and later) has a GPIO preset **"KM271-WiFi v2.0 (ESP32-S3)"** with exactly these pins.

## Power Supply

![Power supply, simplified (IEC symbols)](../IMG/KM271-WiFi-v2-power.svg)

The two 5 V sources are combined by Schottky diodes: D8 for USB VBUS and D9 for the Buderus 5 V (edge connector pin 1, via R33). The board can therefore be powered from the Buderus control unit, from USB, or from both at the same time. No jumper has to be set. Because of the diode drop, the +5 V rail is about 0.3 to 0.4 V below the source voltage. The Buderus input is protected by the TVS diode D10 (SMAJ5.0A).

The 3.3 V rail comes from a TPS62162 step-down converter (U8, 1 A, fixed 3.3 V, L1 2.2 µH, C28 10 µF input, C29 22 µF output). It handles the WiFi transmit peaks of the ESP32-S3 and extensions like the W5500 Ethernet module, and it draws far less current from the often weak 5 V supply of the Buderus controller than the former LDO. C7 (+5 V) and C8 (+3.3 V) are 220 µF polymer capacitors that buffer short load peaks.

| Part | Default | Function |
|------|---------|----------|
| R78 | 0 Ω, populated | step-down converter output to +3V3 |
| R79 | DNP | LDO output to +3V3 (alternative) |
| U2, C4 | DNP | AZ1117 LDO and its output capacitor (alternative) |
| R33 | 0 Ω, populated | Buderus 5 V (edge connector pin 1) to the supply |

Never populate R78 and R79 at the same time. If you want to supply the board with 3.3 V directly (e.g. through J6 or J7), remove R78.

### 5 V monitor

IO4 measures the +5 V rail through the divider R5 (100 kΩ) / R12 (47 kΩ), i.e. the ADC sees 32 % of the rail. The measurement is taken behind the diodes D8/D9, so expect 0.3 to 0.4 V less than the Buderus or USB voltage. Calibrate the factor in your firmware against a multimeter (pin 7 (+5 V) to pin 1 (GND) of J6).

## Buderus Interface (Edge Connector J1)

The board plugs into the KM271 slot of the Logamatic. Each used finger is routed through a 0 Ω resistor (R33–R40), the unused pins 9–12 have DNP resistors (R41–R44).

| J1 pin | Signal | On the board |
|--------|--------|--------------|
| 1 | +5 V from the Logamatic | R33 → D9 → +5 V |
| 2 | GND | R34 |
| 3, 4, 7, 8 | exhaust temperature sensor | R35, R36, R39, R40, see below |
| 5 | data from the Logamatic | R37 → U4 → R3 → IO18 |
| 6 | data to the Logamatic | IO17 → U5 → R1 → R38 |

U4 and U5 are single-gate buffers (SN74LV1T34) that translate between the 5 V levels of the Logamatic and the 3.3 V of the ESP32-S3. R2 (10 kΩ) pulls the receive line up to 5 V. R10/R31 (DNP) can bridge the buffers if needed. The firmware talks to the Logamatic with 2400 Bd, 8N1 and the 3964R protocol.

## Exhaust Temperature Sensor (J5, option)

J5 ("EXHTS") takes the exhaust temperature sensor of the Logamatic (NTC 100 kΩ). The sensor is connected to the Logamatic through the edge connector, so the value is shown on the Logamatic display as `ABGAS`/`EXHAUST` and is also transmitted via the KM271 protocol. The ESP32-S3 does not measure it itself. D5 (BZX84C5V1) is not populated on purpose: with D5, temperatures below about 80 °C would be shown too high. Details, measurements and a simulation are in the document *Abgassensor* (`DOC/Abgassensor`).

## USB and Programming

![USB data path, simplified (IEC symbols)](../IMG/KM271-WiFi-v2-usb.svg)

The USB Mini-B connector J2 supplies power and carries data. Behind the connector the data lines first run through the ESD protection array U3 (SRV05-4, in-line), then through the 3-pad solder jumpers JP1 (D+) and JP2 (D−):

| JP1/JP2 | Data path | Use |
|---------|-----------|-----|
| pads 1–2 bridged (default) | native USB of the ESP32-S3 (IO19/IO20 via R70/R69 22 Ω, right at the module) | flashing, serial console, no driver needed |
| pads 2–3 bridged | CP2102N USB-serial converter U10 → UART0 | option, e.g. for recovery |

Always change JP1 and JP2 together, and never bridge all three pads.

### Native USB (default)

The ESP32-S3 has a built-in USB-Serial/JTAG controller. On the PC it shows up as a serial port (Linux `/dev/ttyACM0`, Windows `COMx`, "USB JTAG/serial debug unit"); Windows 10/11, Linux and macOS have the driver built in. esptool, the ESPHome dashboard and web flashers (Chrome/Edge) can reset the ESP32-S3 into the bootloader on their own, so BOOT and RESET normally do not need to be pressed.

If the running firmware has crashed or uses the USB pins otherwise, force the bootloader manually: hold **BOOT** (SW3), press and release **RESET** (SW4), then release BOOT.

### CP2102N (option)

U10 (Silicon Labs CP2102N) is connected to UART0 (IO43/IO44) through R76/R77 (220 Ω). The classic two-transistor circuit (Q1, Q2) drives EN and IO0 from DTR/RTS, so esptool resets automatically. The CP2102N is supplied from +3.3 V and detects a USB host through the VBUS divider R71/R72. D7 (green) and D6 (yellow) next to the converter show RX/TX traffic. To use it, it must be populated and JP1/JP2 moved to pads 2–3. Windows may need the [CP210x VCP driver](https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers).

### DEBUG header J4 (option)

J4 breaks out UART0 for an external USB-serial adapter (e.g. ESP-PROG). It is not populated by default.

| J4 pin | Signal |
|--------|--------|
| 1 | +3V3 |
| 2 | IO0 |
| 3 | EN |
| 4 | TX (IO43) |
| 5 | RX (IO44) |
| 6 | GND |

If the CP2102N option is populated, do not use J4 and the CP2102N at the same time, both drive the same UART lines.

## Sensor Terminal J6 (option)

J6 ("ASENS") is a WAGO 2086-1208 push-in terminal. It provides power and three analog inputs plus OneWire. The pin names are printed on the bottom side.

| J6 pin | Signal | ESP32-S3 | Circuit (default) |
|--------|--------|----------|-------------------|
| 1 | GND | | |
| 2 | CH7 | IO8 | R9 680 Ω series, R16 1 kΩ pull-down, C15 100 nF (oil counter) |
| 3 | GND | | |
| 4 | CH6 | IO7 | R8 0 Ω, R51 1 kΩ pull-up, C17 100 nF |
| 5 | +3V3 | | via R65 0 Ω |
| 6 | CH5 | IO6 | R7 0 Ω, R50 1 kΩ pull-up, C16 100 nF |
| 7 | +5 V | | via R64 0 Ω |
| 8 | OW | IO15 | R6 22 Ω series, R49 1 kΩ pull-up |

The pull-ups R49–R52 share a common node that is fed from +3.3 V through R57 (0 Ω). Alternatively, populate R53 instead of R57 so that IO5 (VDRV) switches the sensor supply. R13–R15 (pull-downs) and R52 (pull-up on CH7) are not populated.

**Analog inputs (CH5, CH6):** With the 1 kΩ pull-up you get a simple voltage divider. For example, a 10 kΩ NTC between pin 6 and GND can be read with ESPHome by chaining the `adc`, `resistance` and `ntc` platforms (see the [ESPHome NTC documentation](https://esphome.io/components/sensor/ntc.html)).

**Oil counter (CH7):** This input has a pull-down and a series resistor, so it suits a counter output that switches to the supply (+5 V from pin 7). R9 and R16 divide 5 V down to 2.98 V at the ESP32-S3. A counter that switches to +3.3 V only reaches 1.96 V, which is not a safe high level.

**OneWire (IO15):** OneWire runs directly on IO15 and is ready to use. R49 (1 kΩ) suits short lines. Depending on bus length and number of devices, a different value may work better, see [Guidelines for Reliable Long Line 1-Wire Networks](https://www.analog.com/en/technical-articles/guidelines-for-reliable-long-line-1wire-networks.html). DS18B20 sensors do not work with parasite power above 85 °C, which is common at heating systems, so supply them from pin 5 (+3.3 V) or pin 7 (+5 V).

The terminal can also be used to supply the board with 5 V or 3.3 V.

## Extension Header J7

J7 carries SPI, I2C, an interrupt line and power, e.g. for a display or the Ethernet extension. All signal lines have series resistors: 100 Ω for SPI (R45–R48, lower emission of the SPI clock) and 22 Ω for I2C and nINT (R54–R56). I2C is connected directly to the ESP32-S3 (no level shifter anymore), R4/R30 (4.7 kΩ) pull SDA/SCL up to 3.3 V, R63 (4.7 kΩ) pulls nINT up. **All signals are 3.3 V only.**

| J7 pin | Signal | ESP32-S3 | Description |
|--------|--------|----------|-------------|
| 1 | +5V | | +5 V behind the diode OR |
| 2 | +3V3 | | +3.3 V |
| 3 | nCS | IO10 | SPI chip select, active low |
| 4 | SCL | IO9 | I2C clock |
| 5 | MISO | IO13 | SPI MISO |
| 6 | SDA | IO16 | I2C data / W5500 reset (Ethernet extension) |
| 7 | MOSI | IO11 | SPI MOSI |
| 8 | nINT | IO14 | interrupt, active low |
| 9 | SCLK | IO12 | SPI clock |
| 10 | GND | | ground |

Feel free to create your own extensions and send me your creations (preferably as a pull request to this repository).

### Ethernet extension (W5500)

The Ethernet extension plugs onto J7 and uses SPI. Its reset input is wired to J7.6, which is SDA on the main board. Therefore I2C devices on J7 and the Ethernet extension cannot be used at the same time. Settings for the firmware:

| W5500 | GPIO |
|-------|------|
| SCLK | 12 |
| MOSI | 11 |
| MISO | 13 |
| CS | 10 |
| INT | 14 |
| RST | 16 |

In dewenni's firmware for the ESP32-S3, these values are the defaults of a fresh configuration. The option "Enable level shifter" is not needed on v2.0 boards (there is no level shifter anymore). The extension is powered from the 3.3 V rail of the main board (extensions up to w5500 v0.1.x: close solder jumper JP4 on the extension).

## Buttons and LEDs

| Part | Label | Connected to | Default |
|------|-------|--------------|---------|
| SW3 | BOOT | IO0 | populated |
| SW4 | RESET | EN | populated |
| SW2 | USER 1 | IO41 | option |
| SW1 | USER 2 | IO42 | option |
| D1 | IO21 | green | WiFi status |
| D2 | IO38 | green | heartbeat |
| D3 | IO39 | yellow | log mode |
| D4 | IO40 | red | free |

The USER buttons switch to GND. Use the internal pull-ups of the ESP32-S3.

## Documents and Sources

Every [release](https://github.com/the78mole/km271-wifi/releases/latest) contains the schematic and the PCB as PDF, the BOM and the production files. The requirements and the architecture of the board are maintained with StrictDoc and published on GitHub Pages.

<div style="page-break-after: always"></div>

## Older Boards (ESP32-WROOM-32)

Boards up to v1.x use an ESP32-WROOM-32 and differ in several points. In short:

| Topic | Up to v1.x | v2.0 |
|-------|------------|------|
| Microcontroller | ESP32-WROOM-32(D) | ESP32-S3-WROOM-1 |
| 3.3 V | AZ1117 LDO | TPS62162 step-down |
| 5 V source | power select header J3 or 0 Ω resistors | automatic diode OR |
| Flashing | external adapter on J4 (DEBUG) | USB connector J2 |
| I2C on J7 | behind PCA9306 level shifter (enable IO12) | direct |
| Buderus UART | RX IO4, TX IO2 | RX IO18, TX IO17 |

GPIOs of the older boards: LEDs IO21 (green), IO22 (green), IO17 (yellow), IO25 (red); USER buttons IO26/IO27; OneWire IO32; 5 V monitor IO36; J6 analog inputs IO33/IO34/IO35; I2C SCL IO16, SDA IO13, nINT IO14; SPI nCS IO15, MOSI IO23, SCLK IO18, MISO IO19. For the Ethernet extension: CLK 18, MOSI 23, MISO 19, CS 15, INT 14, RST 13, level shifter enable IO12.

### Power select header J3 (up to v1.x)

By default the board is powered from the Buderus control unit through two 0 Ω resistors. If the power select header J3 is populated, these resistors are not, and jumpers take over: the bottom jumper selects the Buderus 5 V, moving it up selects USB 5 V. The middle jumper connects the LDO output to the 3.3 V rail; remove it only if you supply 3.3 V yourself. USB was only a power input on these boards.

### Flashing (up to v1.x)

These boards have no USB-serial converter. Flash them through J4 (DEBUG) with an external USB-serial adapter, e.g. an ESP-PROG. If your adapter has no auto-reset, press BOOT and RESET together when esptool tries to connect, then release RESET first.

The I2C EEPROM, the I2C-OneWire bridge (DS2484) and the test points of these boards no longer exist on v2.0.

---

**Have some fun with your oil burner, until it gets retired by a heat pump** :-)
