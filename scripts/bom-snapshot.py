#!/usr/bin/env python3
"""BOM snapshot with JLCPCB prices and stock for the GitHub Pages site.

Reads the JLCPCB BOM (KM217-WiFi/KM217-WiFi_BOM_JLC.csv), asks JLCPCB once per
LCSC part for price breaks and stock and writes

  <out>/index.md        page for the Pages site (tile "BOM snapshot")
  <out>/bom-snapshot.json  raw data of the snapshot
  <out>/bom-snapshot.csv   table with prices per board quantity

The prices are an indication at the time of the build (usually the release).
JLCPCB's part search is an unofficial interface without a key: if it cannot be
reached, the page is still written, with the BOM and without prices, and the
script exits with 0 so the Pages build does not fail.

Usage:
  scripts/bom-snapshot.py --out build/pages-src/bom [--version v2.0.0]
                          [--bom KM217-WiFi/KM217-WiFi_BOM_JLC.csv]
                          [--boards 10,100] [--cache snapshot.json] [--offline]
"""

import argparse
import csv
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = ("https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/"
       "smtGood/selectSmtComponentList")
PART_URL = "https://jlcpcb.com/partdetail/{suffix}"
LCSC_URL = "https://www.lcsc.com/product-detail/{code}.html"
EXT_FEE = 3.0  # USD feeder loading fee per unique extended part and order


def query(code, retries=3):
    body = json.dumps({"keyword": code, "currentPage": 1,
                       "pageSize": 10}).encode()
    req = urllib.request.Request(API, data=body, headers={
        "Content-Type": "application/json",
        "User-Agent": "km271-wifi-bom-snapshot",
    })
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
            hits = data["data"]["componentPageInfo"]["list"] or []
            for h in hits:
                if h.get("componentCode") == code:
                    return h
            return None
        except (urllib.error.URLError, TimeoutError, KeyError,
                TypeError, ValueError) as e:
            err = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"{code}: {err}")


def unit_price(prices, n):
    for p in prices or []:
        end = p.get("endNumber", -1)
        if n >= p["startNumber"] and (end in (-1, None) or n <= end):
            return p["productPrice"]
    return prices[-1]["productPrice"] if prices else None


def part_kind(info):
    if not info:
        return "not found"
    if info.get("componentLibraryType") == "base":
        return "Basic"
    if info.get("preferredComponentFlag"):
        return "Preferred"
    return "Extended"


def load_bom(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return [dict(ref=r["Designator"], value=r["Value"],
                 footprint=r["Footprint"].split(":")[-1],
                 lcsc=(r.get("LCSC Part #") or "").strip(),
                 qty=int(r["Qty"])) for r in rows]


def money(v):
    return "–" if v is None else f"{v:,.2f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--bom", default="KM217-WiFi/KM217-WiFi_BOM_JLC.csv")
    ap.add_argument("--out", required=True)
    ap.add_argument("--version", default="")
    ap.add_argument("--boards", default="10,100")
    ap.add_argument("--cache", help="use part data from an earlier snapshot JSON")
    ap.add_argument("--offline", action="store_true",
                    help="do not query JLCPCB (with --cache: use cached data)")
    args = ap.parse_args()

    boards = [int(x) for x in args.boards.split(",")]
    bom = load_bom(args.bom)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    cache = {}
    if args.cache and Path(args.cache).exists():
        for line in json.loads(Path(args.cache).read_text())["lines"]:
            if line.get("jlc"):
                cache[line["lcsc"]] = line["jlc"]

    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    errors = []
    for line in bom:
        info = None
        if line["lcsc"]:
            if args.offline or line["lcsc"] in cache:
                info = cache.get(line["lcsc"])
            else:
                try:
                    info = query(line["lcsc"])
                except RuntimeError as e:
                    errors.append(str(e))
                time.sleep(0.4)
        line["jlc"] = None if not info else {
            k: info.get(k) for k in (
                "componentCode", "componentLibraryType",
                "preferredComponentFlag", "stockCount", "componentModelEn",
                "componentBrandEn", "componentPrices", "urlSuffix",
                "describe")}
        j = line["jlc"] or {}
        line["kind"] = part_kind(j) if line["lcsc"] else "no LCSC"
        line["stock"] = j.get("stockCount")
        line["cost"] = {}
        for n in boards:
            up = unit_price(j.get("componentPrices"), line["qty"] * n)
            line["cost"][n] = None if up is None else dict(
                unit=up, per_board=up * line["qty"])

    if errors and len(errors) == len([b for b in bom if b["lcsc"]]):
        print("JLCPCB not reachable, writing the BOM without prices",
              file=sys.stderr)
    for e in errors:
        print("warning:", e, file=sys.stderr)

    ext = sorted({b["lcsc"] for b in bom if b["kind"] == "Extended"})
    priced = all(b["cost"][n] for b in bom if b["lcsc"] for n in boards)
    totals = {}
    for n in boards:
        parts = sum(b["cost"][n]["per_board"] for b in bom if b["cost"][n])
        fee = EXT_FEE * len(ext) / n
        totals[n] = dict(parts=parts, ext_fee=fee, sum=parts + fee)

    snap = dict(version=args.version, created=now.isoformat(),
                source=args.bom, boards=boards, extended_parts=ext,
                totals=totals, errors=errors, lines=bom)
    (out / "bom-snapshot.json").write_text(json.dumps(snap, indent=1))

    with open(out / "bom-snapshot.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Value", "Footprint", "Qty", "LCSC", "MPN",
                    "Type", "Stock"] +
                   [h for n in boards for h in (f"Unit @{n}", f"Per board @{n}")])
        for b in bom:
            j = b["jlc"] or {}
            w.writerow([b["ref"], b["value"], b["footprint"], b["qty"],
                        b["lcsc"], j.get("componentModelEn", ""), b["kind"],
                        b["stock"] if b["stock"] is not None else ""] +
                       [x for n in boards for x in (
                           (b["cost"][n]["unit"], round(b["cost"][n]["per_board"], 4))
                           if b["cost"][n] else ("", ""))])

    # ---- Markdown page -------------------------------------------------
    ver = f" {args.version}" if args.version else ""
    md = ["---", "hide:", "  - toc", "---", "", f"# BOM snapshot{ver}", ""]
    md += [
        '!!! note "Indication only"',
        f"    Prices and stock of **JLCPCB** as of **{now:%Y-%m-%d %H:%M} UTC**"
        + (f", taken for release **{args.version}**" if args.version else "")
        + ". They change daily. PCB, assembly and shipping are not included;",
        "    minimum order quantities and attrition of the assembly are left out.",
        "",
    ]
    if errors:
        md += ['!!! warning "Incomplete"',
               f"    {len(errors)} of {len([b for b in bom if b['lcsc']])} "
               "parts could not be queried at JLCPCB. They show no price.", ""]

    md += ["## Cost per board", "",
           "| Boards | Parts per board | Extended part fees per board "
           f"({len(ext)} × {EXT_FEE:.0f} USD / order) | Sum per board |",
           "|---:|---:|---:|---:|"]
    for n in boards:
        t = totals[n]
        md.append(f"| {n} | {money(t['parts'])} USD | {money(t['ext_fee'])} USD"
                  f" | **{money(t['sum'])} USD**{'' if priced else ' (incomplete)'} |")
    md += ["",
           f"{len(bom)} BOM lines, {sum(b['qty'] for b in bom)} parts per board. "
           f"Basic: {sum(b['kind'] == 'Basic' for b in bom)}, "
           f"preferred extended: {sum(b['kind'] == 'Preferred' for b in bom)}, "
           f"extended: {len(ext)} lines.", ""]

    low = [b for b in bom if b["stock"] is not None
           and b["stock"] < b["qty"] * max(boards)]
    if low:
        md += ['!!! warning "Low stock"',
               f"    Not enough stock for {max(boards)} boards: " +
               ", ".join(f"{b['ref']} ({b['lcsc']}, {b['stock']} pcs)" for b in low),
               ""]

    md += ["## Parts", "",
           "| Designator | Value | Qty | LCSC | MPN | Type | Stock | " +
           " | ".join(f"Per board @{n}" for n in boards) + " |",
           "|---|---|---:|---|---|---|---:|" + "---:|" * len(boards)]
    for b in bom:
        j = b["jlc"] or {}
        code = b["lcsc"]
        if j.get("urlSuffix"):
            link = f"[{code}]({PART_URL.format(suffix=j['urlSuffix'])})"
        elif code:
            link = f"[{code}]({LCSC_URL.format(code=code)})"
        else:
            link = "–"
        stock = "–" if b["stock"] is None else f"{b['stock']:,}"
        cells = [money(b["cost"][n]["per_board"]) if b["cost"][n] else "–"
                 for n in boards]
        ref = b["ref"].replace(",", ", ")
        md.append(f"| {ref} | {b['value']} | {b['qty']} | {link} | "
                  f"{j.get('componentModelEn') or ''} | {b['kind']} | {stock} | "
                  + " | ".join(cells) + " |")
    md += ["", "## Files", "",
           "- [bom-snapshot.csv](bom-snapshot.csv): table with unit prices",
           "- [bom-snapshot.json](bom-snapshot.json): raw data incl. all "
           "price breaks",
           f"- Source: `{args.bom}` in the repository, generated from the "
           "schematic with `scripts/export-jlc-bom.sh`", ""]
    (out / "index.md").write_text("\n".join(md))
    print(f"BOM snapshot: {len(bom)} lines, {len(errors)} errors, "
          + ", ".join(f"{n} boards {money(totals[n]['sum'])} USD" for n in boards))


if __name__ == "__main__":
    main()
