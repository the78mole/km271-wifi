# Ethernet Extension (W5500)

[![W5500 extension release](https://img.shields.io/github/v/release/the78mole/km271-wifi?filter=w5500%2F*&label=W5500%20extension&color=2e7d32)](https://github.com/the78mole/km271-wifi/releases?q=w5500&expanded=true)

![Extension mounted on a KM271-WiFi](IMG/KM271-WiFi-ETH-Mounted.jpg)

Wired Ethernet for the KM271-WiFi, e.g. for concrete basements where WiFi does not reach the heating. The extension carries a WIZnet W5500 Ethernet controller with an RJ45 jack and magnetics. It plugs onto the extension header J7 of the main board and talks to the ESP32 over SPI, so it works with the ESP32-S3 (v2.0) as well as with the classic ESP32.

| Front | Back |
|---|---|
| ![Extension, front](IMG/ETH-Ext-Front.jpg) | ![Extension, back](IMG/ETH-Ext-Back.jpg) |

> **Status:** The extension is being revised together with the main board v2.0. Hardware v2.0 still has to be produced, there are no reservations or pre-orders. For news, follow me on [Ko-fi](https://ko-fi.com/the78mole).

## Compatibility

| Main board | Ethernet extension |
|---|---|
| v2.0 (ESP32-S3) | plug in, no modification |
| v0.1.0 (ESP32-WROOM-32) | needs a small fix bridge, see [below](#fix-for-km271-wifi-v010) |
| older boards (0.0.6 and newer) | no ready-made fit; a wired W5500 module works, see [DIY](#diy-w5500-module-with-wires) |

### Versions

The extension has its own version, independent of the main board. Its releases are tagged `w5500/vX.Y.Z` and carry their own Gerber/JLCPCB package, BOM and PDFs ([all extension releases](https://github.com/the78mole/km271-wifi/releases?q=w5500&expanded=true)). The version is also printed on the silkscreen.

| Extension | Main board |
|---|---|
| w5500 v0.1.x | v2.x plug in; v0.1.0 with the fix bridge. Close JP4 before use |
| w5500 v0.2.x | v2.x plug in; v0.1.0 with the fix bridge. PoE on boards before v2.0 only without the Buderus 5 V jumper, see [PoE](#power-over-ethernet-j3-optional) |

Only one of the two can be used on J7: the W5500 reset is wired to J7.6, which is SDA of the I2C bus. **I2C devices on J7 and the Ethernet extension cannot be used at the same time**, because I2C traffic would reset the W5500.

## Power supply

The extension takes its +3.3 V from the main board (J7.2). There is nothing to set. The W5500 draws about 130 to 150 mA; the step-down converter of the v2.0 main board has plenty of reserve. On v0.1.0 the current comes out of the 3.3 V LDO of the main board, which gets warmer by about 0.3 W.

Extensions up to w5500 v0.1.x still have the solder jumpers JP4 and JP5. Close **exactly one** of them, preferably JP4 (+3.3 V of the main board). Without a closed jumper these boards stay dead. The LDO and both jumpers are gone from w5500 v0.2.0 on.

## Power over Ethernet (J3, optional)

J3 is prepared for a plug-on PoE supply. The supply board does not exist yet and J3 is not populated. It is a single row, 1x8, 2.54 mm SMD socket (LCSC [C55218892](https://www.lcsc.com/product-detail/C55218892.html)):

| Pin | Signal | |
|---|---|---|
| 1 / 2 | POE_A1 / POE_A2 | centre taps of the data pairs (from the network cable) |
| 3 / 4 | POE_B1 / POE_B2 | spare pairs (from the network cable) |
| 5 / 6 | not connected | isolation gap |
| 7 | +5 V | output of the PoE supply, feeds the main board through J7.1 |
| 8 | GND | |

The PoE supply must have an isolated 5 V output, 1500 V rms. It feeds the 5 V rail of the main board. The 3.3 V always comes from the main board.

> **Warning, main boards before v2.0:** v2.0 has Schottky diodes (D8/D9) in front of the 5 V rail, so PoE cannot flow back into the heating. Older boards do not have them:
>
> - Boards with the power select header J3 (on the **main board**): remove the lower jumper (Buderus 5 V) **before** you use PoE.
> - Boards with 0 Ω resistors instead of the header: do not use PoE unless these resistors are removed. PoE would feed 5 V back into the Logamatic.

## Mounting

The space above the main board is tight. The extension has to be fixed mechanically and must be well insulated from the main board. The easiest way is a double-sided acrylic adhesive pad between the bottom of the extension and the shielding can of the ESP32 module.

![Preparing the KM271-WiFi](IMG/KM271-WiFi-Preparation.jpg)

1. Unplug the KM271-WiFi from the Logamatic and disconnect USB.
2. Put the adhesive pad on the ESP32 module (or on the bottom of the extension).
3. Plug the extension onto J7 and press it onto the pad.
4. Insert the board back into the Logamatic and connect the network cable.

## Firmware settings

| W5500 | v2.0 (ESP32-S3) | v0.1.0 and older (ESP32) | J7 pin |
|-------|-----------------|--------------------------|--------|
| SCLK | GPIO12 | GPIO18 | J7.9 |
| MOSI | GPIO11 | GPIO23 | J7.7 |
| MISO | GPIO13 | GPIO19 | J7.5 |
| CS | GPIO10 | GPIO15 | J7.3 |
| INT | GPIO14 | GPIO14 | J7.8 |
| RST | GPIO16 | GPIO13 | J7.6 |

### dewenni's firmware

In [dewenni's firmware](https://github.com/dewenni/ESP_Buderus_KM271), open the WebUI, go to the settings, enable **Ethernet (W5500)** and enter the GPIOs from the table. On the ESP32-S3 the values above are the defaults of a fresh configuration. The option "Enable level shifter" is not needed on v2.0 boards, they have no level shifter anymore. Restart the module after saving.

### ESPHome

Add the `ethernet:` block to your YAML and remove the `wifi:` block (ESPHome uses either WiFi or Ethernet). For the v2.0 board (ESP32-S3):

```yaml
ethernet:
  type: W5500
  clk_pin: GPIO12
  mosi_pin: GPIO11
  miso_pin: GPIO13
  cs_pin: GPIO10
  interrupt_pin: GPIO14
  reset_pin: GPIO16
```

For boards with the classic ESP32 (v0.1.0 and older):

```yaml
ethernet:
  type: W5500
  clk_pin: GPIO18
  mosi_pin: GPIO23
  miso_pin: GPIO19
  cs_pin: GPIO15
  interrupt_pin: GPIO14
  reset_pin: GPIO13
```

See also the [ESPHome documentation on Ethernet](https://esphome.io/components/ethernet.html).

## Fix for KM271-WiFi v0.1.0

On v0.1.0 the W5500 reset runs through the I2C level shifter of the main board, which is only enabled by a GPIO. Add a tiny bridge so the reset gets through:

| Bridge | Schematic |
|---|---|
| ![Fix bridge](IMG/KM271-WiFi-Fix-Real.jpg) | ![Fix bridge, schematic](IMG/KM271-WiFi-Fix-Schematics.jpg) |

If you are not experienced with SMD soldering, an insulated wire from the ESP32 to the connector pin works as well:

![Fix with a wire](IMG/KM271-WiFi-Fix-Real-Alt.jpg)

## DIY: W5500 module with wires

dewenni built the first prototype with a cheap W5500 module and Dupont wires; this was the base for the extension. It works for testing, but long loose wires are not stable for permanent use. Wire the module to J7 with the GPIOs from the [table above](#firmware-settings), VCC to J7.2 (+3.3 V) and GND to J7.10.

![W5500 module wired to the KM271-WiFi](IMG/WiredModule.png)

## Files

- [Extension releases](https://github.com/the78mole/km271-wifi/releases?q=w5500&expanded=true): Gerber/JLCPCB package, BOM, schematic and PCB PDFs per version
- [Schematic (PDF)](https://github.com/the78mole/km271-wifi/blob/main/EXTENSIONS/ETH_W5500/Export/ETH_W5500.pdf)
- [KiCad project and production files](https://github.com/the78mole/km271-wifi/tree/main/EXTENSIONS/ETH_W5500)
- [Simulations](DOC/Simulation/README.md) (German): supply, crystal, Ethernet termination, surge, current distribution in the GND plane
- [Requirements and architecture of the extension](https://the78mole.github.io/km271-wifi/requirements/) (StrictDoc, documents "ETH-W5500 Extension")
- [Build your own extension](https://the78mole.github.io/km271-wifi/extensions/build-your-own.html): pinout of J7, space and electrical limits
