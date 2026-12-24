# Software

The KM271-WiFi runs one of two firmwares. Both talk to the Logamatic over the
KM271 protocol (3964R) and integrate with Home Assistant.

<div class="grid cards" markdown>

-   :material-home-thermometer:{ .lg .middle } __dewenni ESP_Buderus_KM271__

    ---

    Feature-rich firmware with its own WebUI, MQTT and Home Assistant
    discovery. Has a GPIO preset for the KM271-WiFi v2.0 (ESP32-S3).

    [:octicons-arrow-right-24: GitHub](https://github.com/dewenni/ESP_Buderus_KM271)

-   :material-home-assistant:{ .lg .middle } __ESPHome__

    ---

    ESPHome configuration and component for a native Home Assistant
    integration.

    [:octicons-arrow-right-24: GitHub](https://github.com/the78mole/ESPhome-KM271-WiFi)
    ·
    [Component](https://github.com/the78mole/esphome_components)

-   :material-usb-flash-drive:{ .lg .middle } __WebTools (flashing)__

    ---

    Flash the ESPHome firmware from the browser over USB (Chrome/Edge).

    [:octicons-arrow-right-24: KM271-WiFi WebTools](https://the78mole.github.io/ESPhome-KM271-WiFi/)

-   :material-book-open-variant:{ .lg .middle } __Flashing step by step__

    ---

    How to flash either firmware is described in the user guides.

    [:octicons-arrow-right-24: English](../DOC/Getting_Started.md#flashing-via-usb)
    ·
    [Deutsch](../DOC/Erste_Schritte.md#flashen-über-usb)

</div>

## 5 V supply calibration

The ADC multiplier of the 5 V monitor is deliberately set far off, so that it
gets calibrated. Find the sensor in your ESPHome YAML:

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

Read the sensor (say 47.3 V) and measure the real 5 V supply, e.g. between
pin 1 and pin 7 of the sensor header (say 4.9 V). The new multiplier is

    4.9 V / 47.3 V * 28.1826 = 2.9196

From v2.0 the 5 V is measured behind the supply selection diodes (D8/D9), so
expect about 0.3 to 0.4 V less than the Buderus or USB supply.

## Further reading

- [Reverse engineering the KM271 (blog)](https://the78mole.de/reverse-engineering-the-buderus-km217/)
- [KM271-WiFi project page (blog)](https://the78mole.de/projects/km271-wifi-howto/)
