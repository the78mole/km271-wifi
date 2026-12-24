# KM271-WiFi (WiFi enabled replacement for the KM271)

<p align="center">
  <a href="https://the78mole.github.io/km271-wifi/"><img src="https://img.shields.io/badge/%F0%9F%93%96%20Documentation-the78mole.github.io%2Fkm271--wifi-ff5722?style=for-the-badge" alt="Documentation on GitHub Pages" height="48"></a>
</p>

![Buderus Logamatic 2107 M grey](IMG/Logamatic_2107M_grey.PNG)

[![Main board release](https://img.shields.io/github/v/release/the78mole/km271-wifi?filter=v*&label=main%20board)](https://github.com/the78mole/km271-wifi/releases/latest)
[![W5500 extension release](https://img.shields.io/github/v/release/the78mole/km271-wifi?filter=w5500%2F*&label=W5500%20extension&color=2e7d32)](https://github.com/the78mole/km271-wifi/releases?q=w5500&expanded=true)
[![GitHub Release Date](https://img.shields.io/github/release-date/the78mole/km271-wifi)](https://github.com/the78mole/km271-wifi/releases/latest)
[![Release](https://img.shields.io/github/actions/workflow/status/the78mole/km271-wifi/release.yml?label=release%20build)](https://github.com/the78mole/km271-wifi/actions/workflows/release.yml)
[![Pages](https://img.shields.io/github/actions/workflow/status/the78mole/km271-wifi/requirements.yml?label=pages)](https://github.com/the78mole/km271-wifi/actions/workflows/requirements.yml)
[![License: TAPR OHL 1.0](https://img.shields.io/badge/license-TAPR%20OHL%201.0-blue)](LICENSE)
[![KiCad 10](https://img.shields.io/badge/KiCad-10-314cb0?logo=kicad&logoColor=white)](https://www.kicad.org/)
[![ESP32-S3](https://img.shields.io/badge/MCU-ESP32--S3-e7352c?logo=espressif&logoColor=white)](DOC/Hardware%20Description.md)
[![Open Issues](https://img.shields.io/github/issues/the78mole/km271-wifi)](https://github.com/the78mole/km271-wifi/issues)
[![Last Commit](https://img.shields.io/github/last-commit/the78mole/km271-wifi)](https://github.com/the78mole/km271-wifi/commits/main)
[![Stars](https://img.shields.io/github/stars/the78mole/km271-wifi?style=social)](https://github.com/the78mole/km271-wifi/stargazers)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-follow%20for%20news-ff5e5b?logo=kofi&logoColor=white)](https://ko-fi.com/the78mole)
[![Matrix](https://img.shields.io/badge/Matrix-%23molesblog-000000?logo=matrix&logoColor=white)](https://matrix.to/#/#molesblog:matrix.org)

The full documentation (user guides, hardware, software, requirements and a BOM snapshot) is published on **[the78mole.github.io/km271-wifi](https://the78mole.github.io/km271-wifi/)** with every release.

If you just received a module, you can find help with installation here:

  - [Getting Started Guide](DOC/Getting_Started.md)
  - [Erste Schritte](DOC/Erste_Schritte.md)

PDF versions of all guides are attached to every [release](https://github.com/the78mole/km271-wifi/releases/latest). Original Buderus documents (service manuals, 3964R protocol) are in [DOC/sources](DOC/sources/README.md).

This piece of hardware is a direct replacement for the Buderus KM271 to control a buderus heating system with Logamatic 2107 controller board. Maybe other controllers are supported. Please file an issue (or better a PR) if you have my module running in other Buderus heating controllers, so I can add them here.

This hardware and its documentation is released under the *TAPR Open Hardware License* Version 1.0 (May 25, 2007). 
A [copy of the license](LICENSE.txt) is included here or can be accessed in multiple formats on [tapr.org](https://tapr.org/the-tapr-open-hardware-license/). 

For more details, have a look in the:

  * [hardware description](DOC/Hardware%20Description.md)
  * [requirements and architecture](KM217-WiFi/req/README.md) (StrictDoc, rendered on GitHub Pages with every release)
  * [interactive BOM](https://htmlpreview.github.io/?https://github.com/the78mole/km271-wifi/blob/main/KM217-WiFi/bom/ibom_0.1.0.html)

A how-to for getting the module running is also on my [blog](https://the78mole.de/projects/km271-wifi-howto/).

![KM271-WiFi_0.1.0](IMG/KM271-WiFi-0.1.0.jpg)

## Hardware v2.0 (in preparation)

The next revision replaces the 3.3V LDO by a step-down converter and adds a USB-serial converter (CP2102N) with auto-reset to the USB port. The board can then be flashed directly over USB, e.g. with the [KM271-WiFi WebTools](https://the78mole.github.io/ESPhome-KM271-WiFi/), and USB and Buderus power can be connected at the same time. The power select header J3 is gone. Details are in the [hardware description](DOC/Hardware%20Description.md) and the [changelog](KM217-WiFi/CHANGELOG.md).

The JLCPCB BOM is generated from the schematic with `scripts/export-jlc-bom.sh` (needs `kicad-cli` 10).

## Extensions

The [Ethernet extension (W5500)](EXTENSIONS/ETH_W5500/README.md) adds wired networking via the extension header J7. All extensions and a guide to build your own are on the [documentation site](https://the78mole.github.io/km271-wifi/extensions/index.html).

![KM271-WiFi_0.1.0_ETH-Ext](IMG/KM271-WiFi-0.1.0-ETH-Ext.jpg)

## Improvements / ToDo

 * Add a OneWire temperature Sensor on the board itself
 * Fix a minor bug with external I2C pull-up (tie them to PCA9306 selectable supply)
 * ~~Flash over USB without external programmer~~ (v2.0)
 * ~~Replace the LDO by a step-down converter~~ (v2.0)

## Firmware Management

This project includes a comprehensive firmware management system for easy firmware updates and batch production:

### 🚀 Quick Start

```bash
cd FW
./setup-dev.sh                                    # Setup development environment
uv run scripts/flash_firmware.py                  # List available firmware
uv run scripts/flash_firmware.py blinkenlights    # Flash single device
```

### 📦 Available Firmware Options

- **blinkenlights** - Local PlatformIO test project for hardware validation  
- **km271-esphome** - ESPHome-based KM271 WiFi replacement ([the78mole/ESPhome-KM271-WiFi](https://github.com/the78mole/ESPhome-KM271-WiFi))
- **dewenni-km271** - Feature-rich KM271 firmware ([dewenni/ESP_Buderus_KM271](https://github.com/dewenni/ESP_Buderus_KM271))

All firmware images are automatically downloaded and prepared for flashing using the management scripts.

### 🏭 Batch Production

For manufacturing multiple units:

```bash
uv run scripts/flash_firmware.py blinkenlights --loop
```

- Flash device → Connect next device → Press any key to continue
- Press 'n' to stop and show statistics
- Supports both ESC and 'n' for stopping

### 📖 Documentation

See [`FW/README.md`](FW/README.md) for detailed firmware management documentation, including:

- Setup instructions
- Script usage examples  
- Troubleshooting guide
- Batch production workflows

## 5V Supply Calibration

I decided to set the multiplier very far off the actual value, to make it clear, that you need to calibrate it due to the inaccurate/bad design of the ESP32 ADC with a quite low input impedance and general error.
To calibrate the Buderus 5V voltage monitor, you need to first find out the YAML section of your ESPhome device. It should look like the following:

```yaml
  - platform: adc
    pin: 36
    unit_of_measurement: "V"
    name: "KM217 5V Supply"
    accuracy_decimals: 2
    update_interval: 5s
    attenuation: 6dB
    filters:
      - multiply: 28.1826
      - throttle_average: 60s
```

From v2.0, the 5V is measured behind the supply selection diodes (D8/D9), so expect about 0.3 to 0.4 V less than the voltage of the Buderus or USB supply.

Now look at the readout of your sensor, say it is 47.3V and measure the real voltage of the 5V supply (e.g. Pin 1 to 7 on the sensor header), say you measure 4.9V. Use the multiplier from your YAML and do the following calculation:

    4.9V / 47.3V * 28.1826 = 2.9196

Replace the multiplier by the calculated value and you will get more exact values, close to the 5V.

## Additional Information

  - [Moles Blog - Reverse Engineering KM271](https://the78mole.de/reverse-engineering-the-buderus-km217/)
  - [Moles Blog - KM271-WiFi Project](https://the78mole.de/projects/km271-wifi-howto/)
  - [KM271-WiFi ESPhome Project (GitHub)](https://github.com/the78mole/ESPhome-KM271-WiFi)
  - [KM271-WiFi WebTools (Flashing)](https://the78mole.github.io/ESPhome-KM271-WiFi/)
  - [KM271-Firmware ESPhome Component (GitHub)](https://github.com/the78mole/esphome_components)

Hardware v2.0 still has to be produced; there are no reservations or pre-orders. For news, follow me on [Ko-fi](https://ko-fi.com/the78mole).

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=the78mole/km271-wifi&type=Date)](https://www.star-history.com/#the78mole/km271-wifi&Date)
