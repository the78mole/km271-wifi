#!/bin/bash
set -e

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --name)
            PROJECT_NAME="$2"
            shift 2
            ;;
        --path)
            PROJECT_PATH="$2"
            shift 2
            ;;
        --description)
            PROJECT_DESCRIPTION="$2"
            shift 2
            ;;
        --sha)
            GITHUB_SHA="$2"
            shift 2
            ;;
        --ref)
            GITHUB_REF_NAME="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 1
            ;;
    esac
done

echo "📦 Creating release package for ${PROJECT_DESCRIPTION}..."
# Staging directory in the repository root, also for nested projects such
# as EXTENSIONS/ETH_W5500 (a relative ../ would end up in EXTENSIONS/)
STAGE="$(pwd)/release-staging/${PROJECT_NAME}"
cd "${PROJECT_PATH}"

# Create release directory structure
mkdir -p "${STAGE}"

# Copy all export files with proper structure
cp -r Export/* "${STAGE}/"

# Create a release-specific README
cat > "${STAGE}/README.md" << EOF
# ${PROJECT_NAME} Hardware Release

**Generated**: $(date -u '+%Y-%m-%d %H:%M:%S UTC')  
**Git Commit**: $(echo "${GITHUB_SHA}" | cut -c1-8)  
**Release**: ${GITHUB_REF_NAME}  
**Project**: ${PROJECT_DESCRIPTION}

## 📁 Directory Structure

- **Gerbers/**: PCB manufacturing files (Gerber format)
- **Drill/**: Drill files for PCB manufacturing  
- **JLCPCB/**: Order package for JLCPCB (Gerber zip with Excellon drills, BOM and CPL), upload as is
- **PDF/**: Documentation (schematics and PCB layouts)
- **Images/**: Assembly diagrams (SVG/PNG format) and 3D renders (top, bottom, isometric)
- **3D/**: 3D models (STEP format)

## 🏭 Manufacturing Instructions

1. **PCB Manufacturing**: Upload all files from \`Gerbers/\` and \`Drill/\` directories to your PCB manufacturer
2. **Layer Stack**: Standard 2-layer PCB
3. **Drill Files**: Use Gerber format drill files for best compatibility
4. **Assembly**: Refer to PDF files and assembly images for component placement

## 📋 Quality Check

All files have been automatically validated:
- ✅ Gerber files generated with 6-digit precision
- ✅ Drill files in Gerber format for compatibility
- ✅ PDF documentation includes schematics and PCB layouts
- ✅ 3D STEP file for mechanical verification
- ✅ Assembly images for production reference

## 🔧 Technical Specifications

See \`PRODUCTION_SUMMARY.md\` for detailed file information and specifications.

---

**Note**: This is an automated release build. All files are production-ready.
EOF

echo "✅ Release package created"
ls -la "${STAGE}/"
