#!/bin/bash
set -euo pipefail

# build_wheel.sh - Reproducible Python wheel build script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "🔨 Building Python wheel reproducibly..."

cd "$ROOT_DIR"

# Ensure we have the latest requirements with hashes
echo "📦 Exporting requirements with hashes..."
poetry export --format requirements.txt --with-hashes --output requirements.txt

# Clean previous builds
echo "🧹 Cleaning previous builds..."
rm -rf dist/
rm -rf build/
rm -rf *.egg-info/

# Build wheel and sdist
echo "⚙️  Building wheel and source distribution..."
python -m build --wheel --sdist --outdir dist

# Generate checksums
echo "🔐 Generating SHA256 checksums..."
cd dist
sha256sum *.whl *.tar.gz > sha256sums.txt

echo "📋 Build artifacts:"
ls -la

echo "✅ Wheel build completed successfully!"

# Verify the wheel
echo "🔍 Verifying wheel contents..."
python -m zipfile -l *.whl | head -20

echo "📦 Wheel build summary:"
echo "  - Wheel: $(ls *.whl)"
echo "  - Source: $(ls *.tar.gz)"
echo "  - Checksums: sha256sums.txt"