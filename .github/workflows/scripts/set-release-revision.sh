#!/bin/bash

# Script: set-release-revision.sh
# Purpose: Set the REVISION and CREATION_DATE text variables of a KiCad project
#          to the release version and the release date inside the CI checkout,
#          so that silkscreen, title blocks and PDFs of a release carry the
#          release number (e.g. v2.0.0) and the day it was built.
#          The change is never committed.

set -e

while [[ $# -gt 0 ]]; do
    case $1 in
        --name) PROJECT_NAME="$2"; shift 2 ;;
        --path) PROJECT_PATH="$2"; shift 2 ;;
        --version) VERSION="$2"; shift 2 ;;
        --date) RELEASE_DATE="$2"; shift 2 ;;
        *) echo "Unknown option: $1" >&2; exit 1 ;;
    esac
done

if [[ -z "$PROJECT_NAME" || -z "$PROJECT_PATH" || -z "$VERSION" ]]; then
    echo "❌ Usage: $0 --name NAME --path PATH --version X.Y.Z [--date YYYY-MM-DD]"
    exit 1
fi

REV="v${VERSION#v}"
# Default: today in German local time (the CI runners use UTC)
RELEASE_DATE="${RELEASE_DATE:-$(TZ=Europe/Berlin date +%F)}"
if [[ ! "$RELEASE_DATE" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
    echo "❌ Invalid date: ${RELEASE_DATE} (expected YYYY-MM-DD)" >&2
    exit 1
fi
cd "${PROJECT_PATH}"

# set_var NAME VALUE
set_var() {
    # Project text variable (.kicad_pro, JSON)
    if [[ -f "${PROJECT_NAME}.kicad_pro" ]]; then
        sed -i -E "s/(\"$1\"[[:space:]]*:[[:space:]]*\")[^\"]*\"/\1$2\"/" "${PROJECT_NAME}.kicad_pro"
    fi
    # Board property, which KiCad also resolves as a text variable
    if [[ -f "${PROJECT_NAME}.kicad_pcb" ]]; then
        sed -i -E "s/^([[:space:]]*\(property \"$1\" \")[^\"]*\"/\1$2\"/" "${PROJECT_NAME}.kicad_pcb"
    fi
}

set_var REVISION "$REV"
set_var CREATION_DATE "$RELEASE_DATE"

echo "🏷️  ${PROJECT_NAME}: REVISION set to ${REV}, CREATION_DATE set to ${RELEASE_DATE}:"
grep -h -E '"(REVISION|CREATION_DATE)"' "${PROJECT_NAME}.kicad_pro" "${PROJECT_NAME}.kicad_pcb" || true
