#!/bin/bash
set -euo pipefail

# export_requirements.sh - Export Poetry dependencies with hashes

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "📋 Exporting requirements with hashes for reproducible builds..."

cd "$ROOT_DIR"

# Check if poetry.lock exists and is up to date
if [[ ! -f "poetry.lock" ]]; then
    echo "❌ poetry.lock not found. Run 'poetry lock' first."
    exit 1
fi

# Check if lock file is outdated
if poetry check --lock 2>/dev/null; then
    echo "✅ Poetry lock file is up to date"
else
    echo "⚠️  Poetry lock file may be outdated. Consider running 'poetry lock'"
fi

# Export main dependencies
echo "📦 Exporting main dependencies..."
poetry export \
    --format requirements.txt \
    --with-hashes \
    --output requirements.txt

# Export development dependencies (optional)
if [[ "${EXPORT_DEV:-false}" == "true" ]]; then
    echo "🛠️  Exporting development dependencies..."
    poetry export \
        --format requirements.txt \
        --with dev \
        --with-hashes \
        --output requirements-dev.txt
fi

echo "✅ Requirements exported successfully!"

# Verify the exported file
echo "📊 Requirements file stats:"
echo "  - Main deps: $(wc -l < requirements.txt) lines"
if [[ -f "requirements-dev.txt" ]]; then
    echo "  - Dev deps: $(wc -l < requirements-dev.txt) lines"
fi

echo "🔐 Hash verification:"
if grep -q "sha256:" requirements.txt; then
    echo "  ✅ Hashes present in requirements.txt"
    hash_count=$(grep -c "sha256:" requirements.txt)
    echo "  📈 Number of hashed packages: $hash_count"
else
    echo "  ❌ No hashes found in requirements.txt"
    exit 1
fi

echo "📁 Generated files:"
ls -la requirements*.txt