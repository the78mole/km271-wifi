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

-   :material-lan:{ .lg .middle } __Ethernet extension (W5500)__

    ---

    Wired Ethernet add-on board: assembly, wiring and fixes.

    [:octicons-arrow-right-24: Read](../EXTENSIONS/ETH_W5500/README.md)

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
| [Buderus-Unterlagen](../DOC/sources/README.md) | Original Buderus service manuals and the 3964R protocol |
