#!/bin/bash

# Script: export-3d-renders.sh
# Purpose: Render 3D views of the board (PNG) with kicad-cli pcb render:
#          top, bottom and two isometric views into Export/Images/.
#          Missing 3D models only leave the part out; a render that fails
#          completely (e.g. no headless rendering in the container) is
#          reported as a warning and does not stop the release.

set -e

while [[ $# -gt 0 ]]; do
    case $1 in
        --name) PROJECT_NAME="$2"; shift 2 ;;
        --path) PROJECT_PATH="$2"; shift 2 ;;
        --description) PROJECT_DESCRIPTION="$2"; shift 2 ;;
        *) echo "Unknown option: $1" >&2; exit 1 ;;
    esac
done

if [[ -z "$PROJECT_NAME" || -z "$PROJECT_PATH" || -z "$PROJECT_DESCRIPTION" ]]; then
    echo "❌ Usage: $0 --name NAME --path PATH --description DESC"
    exit 1
fi

echo "🧊 Rendering 3D views for ${PROJECT_DESCRIPTION}..."
cd "${PROJECT_PATH}"
mkdir -p Export/Images

FAILED=0
render() {
    local name="$1"; shift
    local out="Export/Images/${PROJECT_NAME}-3D-${name}.png"
    if kicad-cli pcb render --quality high --width 2400 --height 1500 \
         --output "$out" "$@" "${PROJECT_NAME}.kicad_pcb" && [[ -s "$out" ]]; then
        echo "✅ ${out}"
    else
        echo "⚠️  Render '${name}' failed"
        FAILED=$((FAILED + 1))
    fi
}

render Top      --side top    --zoom 1.4
render Bottom   --side bottom --zoom 1.4
render Iso-Top    --side top    --rotate '-50,0,25'  --perspective --floor --zoom 1.05
render Iso-Bottom --side bottom --rotate '-50,0,-25' --perspective --floor --zoom 1.05

ls -la Export/Images/
if [[ $FAILED -gt 0 ]]; then
    echo "::warning::${PROJECT_NAME}: ${FAILED} 3D render(s) failed"
fi
exit 0
