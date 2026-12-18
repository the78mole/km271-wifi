#!/usr/bin/env python3
"""Simplified block schematics (IEC 60617 symbols) for DOC/Hardware Description.md.
Run: python3 IMG/src/hw_v2_schematics.py  ->  IMG/KM271-WiFi-v2-power.svg, IMG/KM271-WiFi-v2-usb.svg
Needs: pip install schemdraw (tested with 0.23). Values follow KM217-WiFi/KM217-WiFi.kicad_sch."""
import math
import os

import schemdraw
import schemdraw.elements as elm
from schemdraw.elements import Element2Term
from schemdraw.segments import Segment, SegmentPoly, SegmentText

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GAP = (math.nan, math.nan)
H = 0.25
schemdraw.config(fontsize=10, lw=1.3)


class InductorIEC(Element2Term):
    """Inductor (IEC): filled rectangle."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        w, h = 1.0, 0.14
        self.segments.append(Segment([(0, 0), GAP, (w, 0)]))
        self.segments.append(SegmentPoly([(0, -h), (0, h), (w, h), (w, -h)], fill="black"))


class CapacitorIEC(Element2Term):
    """Capacitor (IEC); polar=True: positive plate as open rectangle."""
    def __init__(self, polar=False, **kwargs):
        super().__init__(**kwargs)
        g = 0.2
        if polar:
            t = 0.1
            self.segments.append(Segment([(0, 0), GAP, (g + t, 0)]))
            self.segments.append(SegmentPoly([(0, -H), (0, H), (t, H), (t, -H)]))
            self.segments.append(Segment([(g + t, H), (g + t, -H)]))
            self.segments.append(SegmentText((-0.12, -H - 0.12), "+", fontsize=10))
        else:
            self.segments.append(Segment([(0, 0), GAP, (0, H), (0, -H), GAP, (g, H), (g, -H), GAP, (g, 0)]))


def shunt(d, make, label, length=1.8):
    """Element (factory) from the current point down to GND; the cursor stays on the rail."""
    d.push()
    make().down().length(length).label(label, loc="bottom", fontsize=10)
    elm.Ground()
    d.pop()


def power():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=1.5, fontsize=11)
        # USB VBUS path (top)
        d.here = (0, 2.2)
        elm.Dot(open=True).label("J2 VBUS (USB)", loc="left")
        elm.Line().right().length(2.6)
        elm.Diode().right().length(1.8).label("D8", loc="top")
        top_end = d.here
        # Buderus path
        d.here = (0, 0)
        elm.Dot(open=True).label("J1 pin 1\n(Buderus 5 V)", loc="left")
        elm.ResistorIEC().right().length(1.6).label("R33 0 Ω", loc="top")
        elm.Dot()
        shunt(d, lambda: elm.Zener().reverse(), "D10")
        elm.Diode().right().length(1.8).label("D9", loc="top")
        elm.Line().right().length(0.8)
        n5 = elm.Dot().label("+5V", loc="top", color="#c05000")
        d.push()
        elm.Line().at(top_end).right().tox(n5.center)
        elm.Line().down().toy(n5.center)
        d.pop()
        elm.Line().right().length(0.8)
        elm.Dot()
        shunt(d, lambda: CapacitorIEC(polar=True), "C7\n220µ")
        elm.Line().right().length(1.2)
        elm.Dot()
        shunt(d, CapacitorIEC, "C28\n10µ")
        elm.Line().right().length(1.8)
        bk = elm.Ic(pins=[elm.IcPin(name="VIN", side="left", slot="2/2"),
                          elm.IcPin(name="EN", side="left", slot="1/2"),
                          elm.IcPin(name="SW", side="right", slot="2/2"),
                          elm.IcPin(name="VOS", side="right", slot="1/2"),
                          elm.IcPin(name="GND", side="bottom")],
                    size=(2.4, 2.0)).anchor("VIN").label("U8 TPS62162", loc="top")
        d.push()
        d.move_from(bk.EN); elm.Line().left().length(0.4); elm.Line().up().toy(bk.VIN); elm.Dot()
        d.pop()
        d.push()
        d.move_from(bk.GND); elm.Line().down().length(0.4); elm.Ground()
        d.pop()
        d.move_from(bk.SW)
        InductorIEC().right().length(1.8).label("L1 2µ2", loc="top")
        out = elm.Dot()
        d.push()
        d.move_from(bk.VOS); elm.Line().right().tox(out.center); elm.Line().up().toy(out.center)
        d.pop()
        elm.Line().right().length(0.8)
        elm.Dot()
        shunt(d, CapacitorIEC, "C29\n22µ")
        elm.ResistorIEC().right().length(1.8).label("R78 0 Ω", loc="top")
        elm.Line().right().length(0.6)
        elm.Dot().label("+3V3", loc="top", color="#208020")
        shunt(d, lambda: CapacitorIEC(polar=True), "C8\n220µ")
        elm.Line().right().length(0.8)
        elm.Dot(open=True).label("ESP32-S3,\nJ6, J7", loc="right")
        # 5 V monitor divider
        d.here = (0, -4.2)
        elm.Dot(open=True).label("+5V", loc="left")
        elm.ResistorIEC().right().length(1.8).label("R5 100k", loc="top")
        elm.Dot()
        shunt(d, elm.ResistorIEC, "R12\n47k", 1.6)
        elm.Line().right().length(1.0)
        elm.Dot(open=True).label("IO4 (5 V monitor)", loc="right")
        d.save(os.path.join(OUT, "KM271-WiFi-v2-power.svg"))


def usb():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2)
        # ESD array U3: both data lines run straight across its pads (in-line)
        x0, x1, y0, y1 = 2.3, 3.9, 0.6, -1.8
        for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
            elm.Line(lw=1.0).at(a).to(b)
        elm.Label().at(((x0 + x1) / 2, y0 + 0.35)).label("U3 SRV05-4 (ESD)", fontsize=9)
        elm.Line().at(((x0 + x1) / 2, y1)).down().length(0.5)
        elm.Ground()
        for i, (name, jp, r, io) in enumerate([("D+", "JP1", "R69", "IO20 (USB_D+)"),
                                               ("D−", "JP2", "R70", "IO19 (USB_D−)")]):
            y = -i * 1.2
            d.here = (0, y)
            elm.Dot(open=True).label(f"J2 {name}", loc="left")
            elm.Line().right().length(5.5)
            elm.Line().right().length(2.0).label(f"{jp} 1–2", loc="top", fontsize=9)
            elm.ResistorIEC().right().length(2.2).label(f"{r} 2,2 Ω", loc="top", fontsize=9)
            elm.Line().right().length(0.6)
            elm.Dot(open=True).label(f"U1 {io}", loc="right")
        d.here = (0, -3.4)
        elm.Label().label("JP1/JP2 on pads 2–3 instead of 1–2: D+/D− → U10 CP2102N (option) → UART0 (IO43/IO44)", halign="left", fontsize=9)
        d.save(os.path.join(OUT, "KM271-WiFi-v2-usb.svg"))


if __name__ == "__main__":
    power()
    usb()
