# Hardware

The KM271-WiFi plugs into the KM271 slot of the Logamatic and is powered from
the controller and/or USB. Schematic, PCB, BOM and production files are
attached to every [release](https://github.com/the78mole/km271-wifi/releases/latest).

<div class="grid cards" markdown>

-   :material-chip:{ .lg .middle } __Hardware description__

    ---

    Board overview, pinout, power supply, USB path and extension headers of
    revision v2.0.

    [:octicons-arrow-right-24: Read](../DOC/Hardware%20Description.md)

-   :material-puzzle-outline:{ .lg .middle } __Extensions__

    ---

    Ethernet extension (W5500) and how to build your own extension for J7.

    [:octicons-arrow-right-24: Read](../extensions/index.md)

-   :material-cursor-default-click-outline:{ .lg .middle } __Interactive BOMs__

    ---

    Clickable placement plan with parts list for the current and older boards:
    [v2.1.3](ibom/ibom-v2.1.3.html), [v2.0.x](ibom/ibom-v2.0.7.html),
    [v1.0.12](ibom/ibom-v1.0.12.html), [v1.0.9](ibom/ibom-v1.0.9.html),
    [v1.0.3](ibom/ibom-v1.0.3.html), [0.1.0](ibom/ibom-0.1.0.html) and earlier.
    Board printed "v1.0.3"? Use the overview.

    [:octicons-arrow-right-24: Find the one for your board](ibom/index.md)

-   :material-history:{ .lg .middle } __Changelog__

    ---

    Changes between the hardware revisions.

    [:octicons-arrow-right-24: Read](../KM217-WiFi/CHANGELOG.md)

-   :material-currency-usd:{ .lg .middle } __BOM snapshot__

    ---

    Parts with JLCPCB prices and stock at the time of the release.

    [:octicons-arrow-right-24: Read](../bom/index.md)

-   :material-clipboard-check-outline:{ .lg .middle } __Requirements__

    ---

    Hardware requirements and architecture in StrictDoc.

    [:octicons-arrow-right-24: Open StrictDoc](../requirements/index.html)

</div>

## Analyses (German)

| Topic | Content |
|---|---|
| [Versorgungsanalyse](../DOC/Power-Analysis/README.md) | LDO vs. buck converter at the Buderus 5 V supply, brown-out margins |
| [Speicherdrossel L1](../DOC/Step-Down-Inductor.md) | Old vs. new step-down inductor, simulation |
| [Abgassensor](../DOC/Abgassensor/README.md) | Exhaust gas temperature input J5, sensor curve and error budget |
| [Lichtsensor](../DOC/Lichtsensor/README.md) | Light sensor on J6 to detect an alarm lamp, untested proposal |
| [Buderus-Unterlagen](../DOC/sources/README.md) | Original Buderus service manuals and the 3964R protocol |
