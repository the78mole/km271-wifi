#!/bin/bash
set -e

VERSION="$1"

echo "📦 Preparing release assets..."

# Create release directory
mkdir -p final-release

# Package hardware releases dynamically
cd release-artifacts

# Create ZIP files for each hardware project
for project_dir in *-release-${VERSION}/; do
  if [ -d "$project_dir" ]; then
    project_name=$(basename "$project_dir" | sed "s/-release-${VERSION}$//")
    
    # Skip documentation directory (handled separately)
    if [ "$project_name" != "Documentation" ]; then
      echo "Packaging ${project_name}..."
      cd "$project_dir"
      zip -r "../../final-release/${project_name}-HardwareRelease-${VERSION}.zip" . -x "*.DS_Store"
      # Schematic/PCB PDFs and 3D renders as separate assets
      for f in PDF/*.pdf Images/*-3D-*.png; do
        [ -f "$f" ] || continue
        base=$(basename "$f"); ext="${base##*.}"
        cp "$f" "../../final-release/${base%.*}-${VERSION}.${ext}"
      done
      # JLCPCB order package as separate assets, ready to upload as is
      if [ -d JLCPCB ]; then
        for f in JLCPCB/*; do
          base=$(basename "$f")
          case "$base" in
            *-JLCPCB-Gerber.zip) cp "$f" "../../final-release/${project_name}-${VERSION}-JLCPCB-Gerber.zip" ;;
            *.csv) cp "$f" "../../final-release/${base%.csv}-${VERSION}.csv" ;;
          esac
        done
      fi
      cd ..
    fi
  fi
done

# Package documentation
if [ -d "Documentation-release-${VERSION}" ]; then
  echo "Packaging Documentation..."
  cd "Documentation-release-${VERSION}"
  zip -r "../../final-release/KM271-WiFi-Documentation-${VERSION}.zip" . -x "*.DS_Store"
  cd ..
fi

# Attach the generated PDF manuals as individual release assets
for pdf in "Documentation-release-${VERSION}"/pdf/*.pdf; do
  if [ -f "$pdf" ]; then
    name=$(basename "$pdf" .pdf)
    cp "$pdf" "../final-release/${name}-${VERSION}.pdf"
    echo "Attached ${name}-${VERSION}.pdf"
  fi
done

cd ../final-release
echo "📋 Final release assets:"
ls -la

# Calculate checksums
echo "🔐 Generating checksums..."
for file in *.zip *.pdf *.csv *.png; do
  if [ -f "$file" ]; then
    sha256sum "$file" >> checksums.txt
  fi
done

echo "📋 Checksums:"
cat checksums.txt
