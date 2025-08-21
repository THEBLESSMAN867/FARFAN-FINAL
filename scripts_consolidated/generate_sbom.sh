#!/bin/bash
set -euo pipefail

# generate_sbom.sh - Generate Software Bill of Materials

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Configuration
IMAGE_NAME="${1:-pdt-ingest:latest}"
OUTPUT_DIR="${ROOT_DIR}/sbom"
PROJECT_NAME="pdt-ingest"
VERSION=$(poetry version --short 2>/dev/null || echo "unknown")

echo "📋 Generating Software Bill of Materials (SBOM)..."
echo "  🐳 Image: $IMAGE_NAME"
echo "  📁 Output: $OUTPUT_DIR"

cd "$ROOT_DIR"

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Check if syft is available
if ! command -v syft &> /dev/null; then
    echo "❌ syft is required but not installed."
    echo "📥 Install syft:"
    echo "   curl -sSfL https://raw.githubusercontent.com/anchore/syft/main/install.sh | sh -s -- -b /usr/local/bin"
    exit 1
fi

echo "🔍 Scanning image for components..."

# Generate SBOM in multiple formats
formats=("spdx-json" "cyclonedx-json" "syft-json")

for format in "${formats[@]}"; do
    output_file="$OUTPUT_DIR/${PROJECT_NAME}-${VERSION}.${format##*-}"
    echo "📄 Generating $format format..."
    
    syft "$IMAGE_NAME" -o "$format=$output_file"
    
    if [[ -f "$output_file" ]]; then
        echo "  ✅ Generated: $(basename "$output_file") ($(wc -c < "$output_file") bytes)"
    else
        echo "  ❌ Failed to generate $format"
    fi
done

# Generate text summary for human reading
echo "📝 Generating human-readable summary..."
syft "$IMAGE_NAME" -o table > "$OUTPUT_DIR/${PROJECT_NAME}-${VERSION}-summary.txt"

echo "🔐 Generating SBOM checksums..."
cd "$OUTPUT_DIR"
sha256sum *.json *.txt > sbom-checksums.txt

echo "✅ SBOM generation completed!"

echo "📊 SBOM Summary:"
echo "  📁 Location: $OUTPUT_DIR"
echo "  📄 Files generated:"
ls -la "$OUTPUT_DIR"

# Validate SBOM if possible
echo "🔍 Validating SBOM..."
if command -v jq &> /dev/null; then
    spdx_file="$OUTPUT_DIR/${PROJECT_NAME}-${VERSION}.json"
    if [[ -f "$spdx_file" ]]; then
        component_count=$(jq '.packages | length' "$spdx_file" 2>/dev/null || echo "unknown")
        echo "  📦 Components found: $component_count"
    fi
fi

echo "🎯 SBOM files ready for compliance and security analysis!"