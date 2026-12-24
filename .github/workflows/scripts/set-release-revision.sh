#!/bin/bash

# Script: set-release-revision.sh
# Purpose: Set the REVISION text variable of a KiCad project to the release
#          version inside the CI checkout, so that silkscreen, title blocks and
#          PDFs of a release carry the release number (e.g. v2.0.0).
#          The change is never committed.

set -e

while [[ $# -gt 0 ]]; do
    case $1 in
        --name) PROJECT_NAME="$2"; shift 2 ;;
        --path) PROJECT_PATH="$2"; shift 2 ;;
        --version) VERSION="$2"; shift 2 ;;
        *) echo "Unknown option: $1" >&2; exit 1 ;;
    esac
done

if [[ -z "$PROJECT_NAME" || -z "$PROJECT_PATH" || -z "$VERSION" ]]; then
    echo "❌ Usage: $0 --name NAME --path PATH --version X.Y.Z"
    exit 1
fi

REV="v${VERSION#v}"
cd "${PROJECT_PATH}"

# Project text variable (.kicad_pro, JSON)
if [[ -f "${PROJECT_NAME}.kicad_pro" ]]; then
    sed -i -E "s/(\"REVISION\"[[:space:]]*:[[:space:]]*\")[^\"]*\"/\1${REV}\"/" "${PROJECT_NAME}.kicad_pro"
fi
# Board property, which KiCad also resolves as ${REVISION}
if [[ -f "${PROJECT_NAME}.kicad_pcb" ]]; then
    sed -i -E "s/^([[:space:]]*\(property \"REVISION\" \")[^\"]*\"/\1${REV}\"/" "${PROJECT_NAME}.kicad_pcb"
fi

echo "🏷️  REVISION for ${PROJECT_NAME} set to ${REV}:"
grep -h -E '"REVISION"|\(property "REVISION"' "${PROJECT_NAME}.kicad_pro" "${PROJECT_NAME}.kicad_pcb" || true
