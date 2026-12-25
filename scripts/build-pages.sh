#!/usr/bin/env bash
# Builds the GitHub Pages site of the KM271-WiFi into build/site:
#
#   /               landing page with tiles (pages/index.md)
#   /DOC/...        user guides and hardware documentation (MkDocs Material)
#   /requirements/  StrictDoc HTML export
#   /downloads/     requirements as PDF, ReqIF and JSON
#   /bom/           BOM snapshot with JLCPCB prices and stock (scripts/bom-snapshot.py)
#
# Usage:
#   pip install -r scripts/pages-requirements.txt
#   scripts/build-pages.sh [--version v2.0.0] [--no-strictdoc] [--no-pdf] [--no-bom]
#
# Local preview after a build:  python3 -m http.server -d build/site
# (or "mkdocs serve" for the docs part only, after one build has assembled build/pages-src)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT}"

VERSION=""
STRICTDOC=1
PDF=1
BOM=1
while [ $# -gt 0 ]; do
  case "$1" in
    --version) VERSION="$2"; shift 2 ;;
    --no-strictdoc) STRICTDOC=0; shift ;;
    --no-pdf) PDF=0; shift ;;
    --no-bom) BOM=0; shift ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 1 ;;
  esac
done

TITLE="KM271-WiFi Requirements${VERSION:+ ${VERSION}}"
SRC=build/pages-src
SITE=build/site
SD=build/strictdoc
rm -rf "${SRC}" "${SITE}"
mkdir -p "${SRC}"

echo "==> Assembling documentation sources in ${SRC}"
cp -r pages/. "${SRC}/"
# DOC/ and IMG/ keep their place, so relative links like ../IMG/x.jpg still work
cp -r DOC "${SRC}/DOC"
mkdir -p "${SRC}/IMG"
find IMG -maxdepth 1 -type f ! -name '*.xcf' -exec cp {} "${SRC}/IMG/" \;
mkdir -p "${SRC}/EXTENSIONS/ETH_W5500" "${SRC}/KM217-WiFi"
cp EXTENSIONS/ETH_W5500/README.md "${SRC}/EXTENSIONS/ETH_W5500/"
cp -r EXTENSIONS/ETH_W5500/IMG "${SRC}/EXTENSIONS/ETH_W5500/IMG"
mkdir -p "${SRC}/EXTENSIONS/ETH_W5500/DOC"
cp -r EXTENSIONS/ETH_W5500/DOC/Simulation "${SRC}/EXTENSIONS/ETH_W5500/DOC/Simulation"
cp EXTENSIONS/Outline.svg "${SRC}/EXTENSIONS/"
cp KM217-WiFi/CHANGELOG.md "${SRC}/KM217-WiFi/"

DL="${SRC}/downloads"
mkdir -p "${DL}"
if [ "${STRICTDOC}" = 1 ]; then
  echo "==> StrictDoc export (${TITLE})"
  FORMATS=html,reqif-sdoc,json
  EXTRA=()
  if [ "${PDF}" = 1 ]; then
    FORMATS="${FORMATS},html2pdf"
    CHROME="$(command -v google-chrome || command -v chromium || command -v chromium-browser || true)"
    [ -n "${CHROME}" ] && EXTRA+=(--chrome-binary "${CHROME}")
  fi
  rm -rf "${SD}"
  strictdoc export . --project-title "${TITLE}" --formats "${FORMATS}" \
    "${EXTRA[@]}" --output-dir "${SD}"
  if [ -d "${SD}/html2pdf/pdf" ]; then
    # both req folders use the same file names, so the folder goes into the name
    (cd "${SD}/html2pdf/pdf" && find . -name '*.pdf' | sort) | while read -r f; do
      n="$(echo "${f#./}" | sed 's#/req/#_#; s#/#_#g; s#\.sdoc\.pdf$#.pdf#')"
      cp "${SD}/html2pdf/pdf/${f#./}" "${DL}/${n}"
    done
  fi
  cp "${SD}/reqif/output.reqif" "${DL}/km271-wifi-requirements.reqif"
  cp "${SD}/json/index.json" "${DL}/km271-wifi-requirements.json"
fi

echo "==> Generating downloads page"
{
  cat <<'MD'
# Downloads

## Releases

Schematic and PCB as PDF, BOM, production files (Gerber, CPL) and the user
guides as PDF are attached to every
[release on GitHub](https://github.com/the78mole/km271-wifi/releases/latest).

## Requirements

Export of the [StrictDoc requirements](../requirements/index.html) of this
release.

MD
  if ls "${DL}"/* >/dev/null 2>&1; then
    echo "| File | Format |"
    echo "|---|---|"
    for f in "${DL}"/*; do
      b="$(basename "$f")"
      case "$b" in
        *.pdf) fmt=PDF ;; *.reqif) fmt=ReqIF ;; *.json) fmt=JSON ;; *) fmt="" ;;
      esac
      echo "| [${b}](${b}) | ${fmt} |"
    done
  else
    echo "_Not part of this build._"
  fi
  cat <<'MD'

## Buderus documents

Original service manuals and the 3964R protocol description are listed on the
[Buderus-Unterlagen](../DOC/sources/README.md) page.
MD
} > "${DL}/index.md"

if [ "${BOM}" = 1 ]; then
  echo "==> BOM snapshot (JLCPCB prices and stock)"
  python3 scripts/bom-snapshot.py --out "${SRC}/bom" --version "${VERSION}"
else
  mkdir -p "${SRC}/bom"
  printf '# BOM snapshot\n\n_Not part of this build._\n' > "${SRC}/bom/index.md"
fi

# placeholder, so MkDocs knows the link target; replaced by the StrictDoc export
mkdir -p "${SRC}/requirements"
cat > "${SRC}/requirements/index.html" <<'HTML'
<!DOCTYPE html><html><head><meta charset="utf-8"><title>Requirements</title></head>
<body><p>The StrictDoc export is not part of this build (--no-strictdoc).</p>
<p><a href="../">Back</a></p></body></html>
HTML

echo "==> MkDocs build"
mkdocs build

if [ "${STRICTDOC}" = 1 ]; then
  echo "==> Adding StrictDoc HTML below /requirements/"
  rm -rf "${SITE}/requirements"
  cp -r "${SD}/html" "${SITE}/requirements"
fi
touch "${SITE}/.nojekyll"
echo "==> Site ready in ${SITE}"
