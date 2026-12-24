# Build your own extension

Everything you need to design an extension for the KM271-WiFi v2.0
(ESP32-S3). Send your design as a pull request, ideally as a KiCad project in
its own folder below `EXTENSIONS/`.

## Extension header J7

2×5 pin header, 2.54 mm pitch, on the top side of the main board.

| J7 pin | Signal | ESP32-S3 | Notes |
|--------|--------|----------|-------|
| 1 | +5V | | +5 V behind the diode OR (0.3 to 0.4 V below the Buderus/USB supply) |
| 2 | +3V3 | | +3.3 V from the step-down converter |
| 3 | nCS | IO10 | SPI chip select, active low, 22 Ω series resistor |
| 4 | SCL | IO9 | I2C clock, 4.7 kΩ pull-up to 3.3 V |
| 5 | MISO | IO13 | SPI MISO, 22 Ω series resistor |
| 6 | SDA | IO16 | I2C data, 4.7 kΩ pull-up to 3.3 V (W5500 reset on the Ethernet extension) |
| 7 | MOSI | IO11 | SPI MOSI, 22 Ω series resistor |
| 8 | nINT | IO14 | interrupt input, active low, 4.7 kΩ pull-up |
| 9 | SCLK | IO12 | SPI clock, 22 Ω series resistor |
| 10 | GND | | ground |

The SPI pins IO10 to IO13 are the FSPI pins of the ESP32-S3 and can run at
full SPI speed. Older boards (ESP32-WROOM-32) use other GPIOs, see the
[hardware description](../DOC/Hardware%20Description.md#older-boards-esp32-wroom-32).

## Electrical limits

!!! warning "3.3 V logic only"
    All signals on J7 are connected directly to the ESP32-S3. They are
    **not 5 V tolerant**. Use a level shifter for 5 V devices.

- **Current:** J7 supplies at least **200 mA from +3V3** in addition to the
  main board. Take larger loads from +5V with your own regulator, but keep in
  mind that the Buderus supply is weak (see the
  [power supply analysis](../DOC/Power-Analysis/README.md)).
- **I2C or SDA as GPIO:** SDA and SCL have pull-ups on the main board. If you
  use SDA for something else (like the reset of the Ethernet extension), no
  other I2C device can be connected at the same time.
- **Supply selection:** If your extension can also run from 5 V, use solder
  jumpers and make sure only one supply path is closed.
- **Decoupling:** Put your own bulk and 100 nF capacitors close to the
  connector. The main board buffers its rails with 220 µF, but long
  extension traces need local decoupling.

## Space and mechanics

![Outline of the space available for extensions](../EXTENSIONS/Outline.svg)

- The extension sits above the main board, plugged onto J7, with a 2×5
  2.54 mm socket. Choose a stack height that clears the ESP32-S3 module.
- The outline above shows the space inside the KM271 slot of the Logamatic.
  FreeCAD models of the board with an extension are in
  [`EXTENSIONS/`](https://github.com/the78mole/km271-wifi/tree/main/EXTENSIONS)
  (`KM271-WiFi_with_Extension.FCStd`, `3d-helper.FCStd`).
- Fix the extension mechanically (e.g. an adhesive pad on the ESP32 module)
  and insulate it from the main board. Keep the area above the ESP32-S3
  antenna free of copper.
- The edges of the main board run in the guide rails of the slot. The
  extension must not protrude beyond them.

## Reference design

The [Ethernet extension](../EXTENSIONS/ETH_W5500/README.md) is a complete
example: KiCad project, production files and
[requirements](../requirements/index.html) are in the repository.
