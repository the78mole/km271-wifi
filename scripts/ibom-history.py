#!/usr/bin/env python3
r"""Generates the interactive BOMs of older board revisions for GitHub Pages.

The result is committed below pages/hardware/ibom/, because the Pages build
has no KiCad. Run this only to add a revision (extend REVISIONS and the page
pages/hardware/ibom/index.md) or to refresh the files:

  docker run --rm --entrypoint python3 -v "$PWD":/repo -w /repo \
    ghcr.io/the78mole/kicaddev:1.7.0 scripts/ibom-history.py [REVISION ...]

Every revision is read from its git tag. Values and DNP flags are taken from
the schematic: in several old tags the PCB had not been updated from it.
"""
import argparse
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "hardware" / "ibom"
PROJECT = "KM217-WiFi"

# "NP" marks parts that were not placed by the assembler (up to 0.0.7 there
# are no DNP flags), "JLC" is the LCSC part number.
OLD = ["NP"]
S3 = ["JLC"]

# tag: (silkscreen revision, extra columns, release date)
# A release date means that the release workflow wrote version and date into
# the project (set-release-revision.sh), so the same is done here.
REVISIONS = {
    "0.0.5": ("0.0.5", OLD, None),
    "0.0.6": ("0.0.6", OLD, None),
    "0.0.7": ("0.0.7", OLD, None),
    "0.0.8": ("0.0.8", [], None),
    "0.1.0": ("0.1.0", [], None),
    "v1.0.3": ("v1.0.2", [], None),
    "v1.0.9": ("v1.0.3", S3, None),
    "v1.0.12": ("v1.0.3", S3, None),
    "v2.0.7": ("v2.0.7", S3, "2026-12-18"),
    "v2.1.3": ("v2.1.3", S3, "2026-12-26"),
}


def run(*cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, **kw)
    if r.returncode:
        sys.exit(f"{cmd[0]} failed:\n{r.stdout.decode(errors='replace')}")


def sync_board(pcb, netlist, title_revision):
    """Take values and DNP flags from the schematic, set the page title."""
    import pcbnew

    parts = {}
    tree = ET.parse(netlist)
    for comp in tree.iter("comp"):
        value = comp.findtext("value") or ""
        dnp = "dnp" in {p.get("name") for p in comp.findall("property")}
        if value.lower() == "np" and not dnp:  # before 0.0.8
            ET.SubElement(comp, "property", name="dnp")
            dnp = True
        parts[comp.get("ref")] = (value, dnp)
    tree.write(netlist, encoding="utf-8", xml_declaration=True)

    board = pcbnew.LoadBoard(str(pcb))
    for fp in board.GetFootprints():
        if fp.GetReference() in parts:
            value, dnp = parts[fp.GetReference()]
            fp.SetValue(value)
            fp.SetDNP(dnp)
    board.GetTitleBlock().SetRevision(title_revision)
    pcbnew.SaveBoard(str(pcb), board)


def build(tag):
    silkscreen, columns, release_date = REVISIONS[tag]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        run("git", "-c", f"safe.directory={ROOT}", "-C", ROOT, "archive",
            "-o", tmp / "src.tar", tag, PROJECT)
        run("tar", "xf", tmp / "src.tar", "-C", tmp)
        project = tmp / PROJECT
        pcb = project / f"{PROJECT}.kicad_pcb"
        netlist = tmp / "netlist.xml"
        if release_date:
            run(ROOT / ".github/workflows/scripts/set-release-revision.sh",
                "--name", PROJECT, "--path", project, "--version", tag,
                "--date", release_date)
        run("kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
            "-o", netlist, project / f"{PROJECT}.kicad_sch")

        # shown in the page header, also the key for the saved check marks
        title = tag if tag == silkscreen else f"{tag} (PCB: {silkscreen})"
        run(sys.executable, __file__, "--sync", pcb, netlist, title)

        fields = ",".join(["Value", "Footprint", "MPN"] + columns)
        run("generate_interactive_bom", pcb, "--no-browser",
            "--dest-dir", OUT, "--name-format", f"ibom-{tag}",
            "--extra-data-file", netlist, "--show-fields", fields,
            "--group-fields", fields, "--dnp-field", "kicad_dnp",
            "--include-tracks", "--include-nets", "--dark-mode",
            "--highlight-pin1", "all",
            env={**os.environ, "INTERACTIVE_HTML_BOM_NO_DISPLAY": "1"})
    html = OUT / f"ibom-{tag}.html"
    print(f"{html.relative_to(ROOT)}  {html.stat().st_size // 1024} KiB")


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "--sync":
        return sync_board(*sys.argv[2:])
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("revision", nargs="*", help="tags to build (default: all)")
    args = ap.parse_args()
    unknown = [t for t in args.revision if t not in REVISIONS]
    if unknown:
        ap.error(f"not in REVISIONS: {', '.join(unknown)}")
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(build, args.revision or REVISIONS))
    # the container runs as root, leave the files to the owner of the checkout
    st = ROOT.stat()
    for f in OUT.glob("ibom-*.html"):
        os.chown(f, st.st_uid, st.st_gid)


if __name__ == "__main__":
    main()
