#!/bin/bash

# Script: export-jlcpcb.sh
# Purpose: Build an order package that can be uploaded to JLCPCB as is:
#   - <name>-JLCPCB-Gerber.zip  Gerbers + Excellon drill files, nothing else
#   - <name>_BOM_JLC.csv        copied from the project (maintained in the repo)
#   - <name>_CPL_JLC.csv        pick-and-place file in JLCPCB's column layout
# BOM and CPL are only produced when the project has a <name>_BOM_JLC.csv.
# Optional per-part placement corrections are read from
# <name>_CPL_corrections.csv (Designator,Rotation,DX,DY; DX/DY in mm,
# added to the exported values, Rotation added modulo 360).

set -e

show_help() {
    cat << EOF
Usage: $0 --name NAME --path PATH --description DESC

Build the JLCPCB order package into PATH/Export/JLCPCB/.
EOF
}

while [[ $# -gt 0 ]]; do
    case $1 in
        --name) PROJECT_NAME="$2"; shift 2 ;;
        --path) PROJECT_PATH="$2"; shift 2 ;;
        --description) PROJECT_DESCRIPTION="$2"; shift 2 ;;
        -h|--help) show_help; exit 0 ;;
        *) echo "Unknown option: $1" >&2; show_help; exit 1 ;;
    esac
done

if [[ -z "$PROJECT_NAME" || -z "$PROJECT_PATH" || -z "$PROJECT_DESCRIPTION" ]]; then
    echo "❌ Error: Missing required parameters"
    show_help
    exit 1
fi

echo "🏭 Building JLCPCB order package for ${PROJECT_DESCRIPTION}..."
cd "${PROJECT_PATH}"

OUT=Export/JLCPCB
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT" "$WORK/gerber"

# Gerbers with Protel extensions, relative to the drill/place origin
kicad-cli pcb export gerbers \
  --output "$WORK/gerber/" \
  --layers "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" \
  --precision 6 \
  --no-x2 \
  --use-drill-file-origin \
  "${PROJECT_NAME}.kicad_pcb"

# Excellon drill files (PTH and NPTH separate), same origin as the Gerbers
kicad-cli pcb export drill \
  --output "$WORK/gerber/" \
  --format excellon \
  --drill-origin plot \
  --excellon-units mm \
  --excellon-separate-th \
  "${PROJECT_NAME}.kicad_pcb"

rm -f "$WORK"/gerber/*.gbrjob
echo "📋 Gerber zip:"
# python3 instead of zip/unzip, which the KiCad container may not ship
python3 - "$WORK/gerber" "$OUT/${PROJECT_NAME}-JLCPCB-Gerber.zip" << 'PY'
import os, sys, zipfile
src, dst = sys.argv[1:3]
with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as z:
    for name in sorted(os.listdir(src)):
        z.write(os.path.join(src, name), name)
        print(f'  {name}')
PY

BOM="${PROJECT_NAME}_BOM_JLC.csv"
if [[ ! -f "$BOM" ]]; then
    echo "ℹ️  No ${BOM} in ${PROJECT_PATH}, skipping BOM and CPL"
    exit 0
fi

# JLCPCB's BOM import does not expand ranges such as "C9-C11" (those parts
# would silently stay unassembled) and deselects a part number that appears
# on more than one line. Write the BOM with every designator spelled out and
# one line per LCSC number.
python3 - "$BOM" "$OUT/${PROJECT_NAME}_BOM_JLC.csv" << 'PY'
import csv, re, sys

src, dst = sys.argv[1:3]
rows = list(csv.DictReader(open(src, newline='')))
fields = list(rows[0].keys()) if rows else []
lcsc_key = next((k for k in ('LCSC Part #', 'LCSC', 'JLCPCB Part #') if k in fields), None)

def expand(designators):
    refs = []
    for s in re.split(r'[,\s]+', designators):
        m = re.fullmatch(r'([A-Za-z_]+)(\d+)-\1?(\d+)', s)
        if m:
            refs += [f'{m[1]}{i}' for i in range(int(m[2]), int(m[3]) + 1)]
        elif s:
            refs.append(s)
    return refs

merged, order = {}, []
for r in rows:
    refs = expand(r['Designator'])
    if 'Qty' in r and r['Qty'].strip() and int(r['Qty']) != len(refs):
        sys.exit(f'❌ BOM line {r["Designator"]}: Qty {r["Qty"]} but {len(refs)} designators')
    key = (r.get(lcsc_key) or '').strip() or r['Designator']
    if key in merged:
        m = merged[key]
        m['refs'] += refs
        if r['Value'] not in m['row']['Value'].split('/'):
            m['row']['Value'] += '/' + r['Value']
    else:
        merged[key] = {'row': dict(r), 'refs': refs}
        order.append(key)

with open(dst, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fields, quoting=csv.QUOTE_ALL)
    w.writeheader()
    for key in order:
        row, refs = merged[key]['row'], merged[key]['refs']
        row['Designator'] = ','.join(refs)
        if 'Qty' in row:
            row['Qty'] = str(len(refs))
        w.writerow(row)
print(f'BOM: {len(rows)} lines in, {len(order)} lines out')
PY

kicad-cli pcb export pos \
  --format csv \
  --units mm \
  --side both \
  --use-drill-file-origin \
  --exclude-dnp \
  --smd-only \
  --output "$WORK/pos.csv" \
  "${PROJECT_NAME}.kicad_pcb"

python3 - "$WORK/pos.csv" "$BOM" "${PROJECT_NAME}_CPL_corrections.csv" "$OUT/${PROJECT_NAME}_CPL_JLC.csv" << 'PY'
import csv, os, re, sys

pos_file, bom_file, corr_file, out_file = sys.argv[1:5]

corr = {}
if os.path.exists(corr_file):
    for r in csv.DictReader(open(corr_file, newline='')):
        corr[r['Designator'].strip()] = (float(r.get('Rotation') or 0),
                                         float(r.get('DX') or 0),
                                         float(r.get('DY') or 0))

rows = []
for r in csv.DictReader(open(pos_file, newline='')):
    ref = r['Ref']
    x, y, rot = float(r['PosX']), float(r['PosY']), float(r['Rot'])
    drot, dx, dy = corr.pop(ref, (0.0, 0.0, 0.0))
    rot = (rot + drot) % 360
    rows.append([ref, f'{x + dx:.4f}mm', f'{y + dy:.4f}mm',
                 'Top' if r['Side'] == 'top' else 'Bottom', f'{rot:g}'])

with open(out_file, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    w.writerows(rows)

errors = []
if corr:
    errors.append(f'corrections for parts not in the placement file: {sorted(corr)}')

# The BOM and the placement file must list the same parts
bom_refs = set()
for r in csv.DictReader(open(bom_file, newline='')):
    lcsc = (r.get('LCSC') or r.get('LCSC Part #') or r.get('JLCPCB Part #') or '').strip()
    refs = set()
    for s in re.split(r'[,\s]+', r.get('Designator', '')):
        m = re.fullmatch(r'([A-Za-z_]+)(\d+)-\1?(\d+)', s)
        if m:  # range such as C9-C11
            refs |= {f'{m[1]}{i}' for i in range(int(m[2]), int(m[3]) + 1)}
        elif s:
            refs.add(s)
    if not lcsc:
        errors.append(f'BOM line without LCSC number: {sorted(refs)}')
    bom_refs |= refs
cpl_refs = {r[0] for r in rows}
if cpl_refs - bom_refs:
    errors.append(f'placed but missing in BOM: {sorted(cpl_refs - bom_refs)}')
if bom_refs - cpl_refs:
    errors.append(f'in BOM but not placed (SMD, not DNP): {sorted(bom_refs - cpl_refs)}')

print(f'CPL: {len(rows)} parts, BOM: {len(bom_refs)} designators')
if errors:
    for e in errors:
        print(f'❌ {e}')
    sys.exit(1)
PY

echo "✅ JLCPCB package ready:"
ls -la "$OUT"
