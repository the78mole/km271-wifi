# Interactive BOMs

Placement plan and parts list of the KM271-WiFi in one page: click a line of
the parts list and the parts light up on the board, or click a part on the
board to find its line. The check marks for "Sourced" and "Placed" are kept in
your browser. Very handy for hand soldering and repairs.

!!! warning "The number printed on the board is not always the release number"

    For the v1.x boards the printed revision lagged behind the release. A board
    printed **v1.0.3** does **not** belong to the release v1.0.3. Please check
    the table first.

## Which one fits my board?

| Printed on the board | Look for | Interactive BOM |
|---|---|---|
| 0.0.5, 0.0.6, 0.0.7, 0.0.8, 0.1.0 | | same number |
| 0.1.1, v1.0.0, v1.0.2 | ESP32-WROOM-32 | [v1.0.3](ibom-v1.0.3.html) |
| **v1.0.3** | ESP32-S3, R87/R88 on the bottom side next to the USB connector | [v1.0.12](ibom-v1.0.12.html) |
| **v1.0.3** | ESP32-S3, no R87/R88 | [v1.0.9](ibom-v1.0.9.html) |
| v1.0.12 | ESP32-S3, solder jumpers JP1/JP2 | [v2.0.7](ibom-v2.0.7.html) |
| v2.0.x | | [v2.0.7](ibom-v2.0.7.html) |
| v2.1.3 | | [v2.1.3](ibom-v2.1.3.html) |

The releases v1.0.6 to v1.0.8 are also printed v1.0.3 and have no R87/R88.
They are intermediate states with a slightly different layout and are not
listed here.

## ESP32-S3 boards

<div class="grid cards" markdown>

-   :material-chip:{ .lg .middle } __v2.1.3__

    ---

    Prototype order of December 2026. Same layout as v2.0.x, changed resistor
    values (SPI, USB, oil meter input).

    [:octicons-arrow-right-24: Open iBOM](ibom-v2.1.3.html)

-   :material-chip:{ .lg .middle } __v2.0.7__

    ---

    For all v2.0.x and v1.0.13 to v1.0.15. USB path selected with the solder
    jumpers JP1/JP2, I2C level shifter removed.

    [:octicons-arrow-right-24: Open iBOM](ibom-v2.0.7.html)

-   :material-chip:{ .lg .middle } __v1.0.12__

    ---

    **Printed v1.0.3.** For v1.0.10 and v1.0.12. USB path selected with
    R69/R70 or R87/R88.

    [:octicons-arrow-right-24: Open iBOM](ibom-v1.0.12.html)

-   :material-chip:{ .lg .middle } __v1.0.9__

    ---

    **Printed v1.0.3.** First S3 generation with step-down converter and
    CP2102N, without R87/R88.

    [:octicons-arrow-right-24: Open iBOM](ibom-v1.0.9.html)

</div>

## ESP32-WROOM-32 boards

<div class="grid cards" markdown>

-   :material-memory:{ .lg .middle } __v1.0.3__

    ---

    **Printed v1.0.2.** Release of September 2025, for v1.0.0 to v1.0.3. Last
    version with the classic ESP32, I2C level shifter U6 populated.

    [:octicons-arrow-right-24: Open iBOM](ibom-v1.0.3.html)

-   :material-memory:{ .lg .middle } __0.1.0__

    ---

    April 2025. Input CH7 (J6) changed for oil meters.

    [:octicons-arrow-right-24: Open iBOM](ibom-0.1.0.html)

-   :material-memory:{ .lg .middle } __0.0.8__

    ---

    February 2024. Same layout as 0.0.7, OneWire pull-up and exhaust sensor
    parts populated.

    [:octicons-arrow-right-24: Open iBOM](ibom-0.0.8.html)

-   :material-memory:{ .lg .middle } __0.0.7__

    ---

    September 2023. C7/C8 with 16 V, minor changes to 0.0.6.

    [:octicons-arrow-right-24: Open iBOM](ibom-0.0.7.html)

-   :material-memory:{ .lg .middle } __0.0.6__

    ---

    April 2023. First version with the extension header J7, USB connector and
    sensor inputs.

    [:octicons-arrow-right-24: Open iBOM](ibom-0.0.6.html)

-   :material-memory:{ .lg .middle } __0.0.5__

    ---

    April 2023. Early version without USB connector and extension header.

    [:octicons-arrow-right-24: Open iBOM](ibom-0.0.5.html)

</div>

## Notes

- Values and "do not populate" marks come from the schematic of the release tag.
  Parts that are not populated are missing in the list, but still drawn on the
  board.
- Up to 0.0.7, `np` in the column **NP** means that the part was not placed by
  the assembler. It is optional or has to be soldered by hand (e.g. connectors).
- The column **JLC** holds the LCSC part number.
- All files are generated with
  [InteractiveHtmlBom](https://github.com/openscopeproject/InteractiveHtmlBom)
  by `scripts/ibom-history.py`.
