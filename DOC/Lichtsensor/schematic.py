#!/usr/bin/env python3
"""Light sensor on J6 pin 4 / CH6 (IEC symbols). Run: python3 schematic.py"""
import os
import sys
import schemdraw
import schemdraw.elements as elm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Power-Analysis"))
from schematics import CapacitorIEC  # noqa: E402  (IEC symbols)

schemdraw.config(fontsize=11, lw=1.3)

with schemdraw.Drawing(show=False) as d:
    d.config(unit=2)
    # board: GPIO - node - R8 - J6
    elm.Dot(open=True).at((0, 0)).label("GPIO34 (ESP32)\nGPIO7 (ESP32-S3)", loc="left")
    elm.Line().right().length(1.6)
    elm.Dot()
    d.push()
    CapacitorIEC().down().length(3).label("C17\n100n", loc="bottom")
    elm.Ground()
    d.pop()
    elm.Line().right().length(1.6)
    n = elm.Dot()
    d.push()
    elm.ResistorIEC().up().length(2.4).label("R51\n1k → 100k…1M", loc="bottom", color="#c05000").color("#c05000")
    elm.Vdd().label("+3V3 (über R57 0 Ω)")
    d.pop()
    elm.ResistorIEC().right().length(2.6).label("R8 0 Ω", loc="top")
    elm.Dot(open=True).label("J6-4", loc="top")
    elm.Line().right().tox(7.6)
    y = -3
    for i, (cls, name) in enumerate(((elm.PhotoresistorIEC, "LDR\nR51 = 100k"),
                                     (elm.NpnPhoto, "Fototransistor\nR51 = 220k"),
                                     (elm.Photodiode, "Fotodiode\nR51 = 1M"))):
        x = 7.6 + i * 3.6
        if i:
            elm.Line().at((x - 3.6, 0)).to((x, 0))
            elm.Line().at((x - 3.6, y)).to((x, y))
        if i < 2:
            elm.Dot().at((x, 0))
            elm.Dot().at((x, y))
        if cls is elm.NpnPhoto:
            q = cls().right().anchor("collector").at((x, -1.0))
            elm.Line().at((x, 0)).to(q.collector)
            elm.Line().at(q.emitter).to((x, y))
        elif cls is elm.Photodiode:
            cls().at((x, y)).to((x, 0))  # cathode at J6-4
        else:
            cls().at((x, 0)).to((x, y))
        elm.Label().at((x, y - 0.35)).label(name, halign="center", valign="top", fontsize=11)
    elm.Line().at((7.6, y)).to((5.8, y))
    elm.Dot(open=True).label("J6-3", loc="top")
    elm.Line().left().length(0.8)
    elm.Ground()
    elm.Label().at((7.6, 1.3)).label("Sensor: nur EINE der drei Varianten anschließen", halign="left", fontsize=12)
    for ext in ("svg", "png"):
        d.save(os.path.join(HERE, f"schaltbild_lichtsensor.{ext}"), dpi=150)
