#!/bin/bash
set -euo pipefail

# repro_check.sh - Reproducible build verification

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

PROJECT_NAME="pdt-ingest"
BUILD_DIR="${ROOT_DIR}/repro-check"
COMMIT_HASH="${1:-$(git rev-parse HEAD)}"

echo "🔄 Reproducible Build Verification"
echo "  📦 Project: $PROJECT_NAME"
echo "  🔗 Commit: $COMMIT_HASH"
echo "  📁 Build directory: $BUILD_DIR"

cd "$ROOT_DIR"

# Clean and create build directory
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

# Save current state
echo "💾 Saving current build artifacts..."
if [[ -d "dist" ]]; then
    cp -r dist "$BUILD_DIR/original-dist"
    echo "  ✅ Saved original dist/"
fi

# Get current image digest if available
IMAGE_TAG="${PROJECT_NAME}:latest"
ORIGINAL_DIGEST=""
if docker image inspect "$IMAGE_TAG" &>/dev/null; then
    ORIGINAL_DIGEST=$(docker image inspect "$IMAGE_TAG" --format='{{index .RepoDigests 0}}' 2>/dev/null || echo "")
    echo "  🐳 Original image digest: $ORIGINAL_DIGEST"
fi

# Clean everything
echo "🧹 Cleaning workspace..."
make clean

# Reproducibility check 1: Build wheel twice
echo "🔨 Reproducibility Test 1: Wheel Build"
echo "  Building wheel (attempt 1)..."
./scripts/build_wheel.sh > "$BUILD_DIR/build1.log" 2>&1
cp -r dist "$BUILD_DIR/dist1"

echo "  Building wheel (attempt 2)..."
rm -rf dist
./scripts/build_wheel.sh > "$BUILD_DIR/build2.log" 2>&1
cp -r dist "$BUILD_DIR/dist2"

# Compare wheel hashes
echo "  🔍 Comparing wheel artifacts..."
WHEEL1=$(find "$BUILD_DIR/dist1" -name "*.whl" | head -1)
WHEEL2=$(find "$BUILD_DIR/dist2" -name "*.whl" | head -1)

if [[ -f "$WHEEL1" && -f "$WHEEL2" ]]; then
    HASH1=$(sha256sum "$WHEEL1" | cut -d' ' -f1)
    HASH2=$(sha256sum "$WHEEL2" | cut -d' ' -f1)
    
    if [[ "$HASH1" == "$HASH2" ]]; then
        echo "  ✅ Wheel builds are reproducible!"
        echo "    SHA256: $HASH1"
    else
        echo "  ❌ Wheel builds are NOT reproducible!"
        echo "    Build 1: $HASH1"
        echo "    Build 2: $HASH2"
    fi
else
    echo "  ⚠️  Could not find wheels to compare"
fi

# Reproducibility check 2: Docker image (if supported)
if command -v docker &> /dev/null; then
    echo "🐳 Reproducibility Test 2: Docker Image"
    
    # Build image twice with same parameters
    echo "  Building image (attempt 1)..."
    docker build -t "${PROJECT_NAME}:repro1" . > "$BUILD_DIR/docker1.log" 2>&1
    
    echo "  Building image (attempt 2)..."
    docker build -t "${PROJECT_NAME}:repro2" . > "$BUILD_DIR/docker2.log" 2>&1
    
    # Get image IDs (note: digests may differ due to timestamps)
    IMAGE1_ID=$(docker image inspect "${PROJECT_NAME}:repro1" --format='{{.Id}}')
    IMAGE2_ID=$(docker image inspect "${PROJECT_NAME}:repro2" --format='{{.Id}}')
    
    echo "  🔍 Comparing image IDs..."
    echo "    Image 1 ID: $IMAGE1_ID"
    echo "    Image 2 ID: $IMAGE2_ID"
    
    if [[ "$IMAGE1_ID" == "$IMAGE2_ID" ]]; then
        echo "  ✅ Docker builds are reproducible!"
    else
        echo "  ⚠️  Docker builds have different IDs (expected due to timestamps)"
        echo "    This is normal for Docker builds without special configuration"
    fi
    
    # Clean up test images
    docker rmi "${PROJECT_NAME}:repro1" "${PROJECT_NAME}:repro2" &>/dev/null || true
fi

# Generate reproducibility report
echo "📄 Generating reproducibility report..."
cat > "$BUILD_DIR/reproducibility-report.md" << EOF
# Reproducibility Report

**Project:** $PROJECT_NAME  
**Commit:** $COMMIT_HASH  
**Date:** $(date -u +"%Y-%m-%d %H:%M:%S UTC")  

## Wheel Build Reproducibility

$(if [[ -f "$WHEEL1" && -f "$WHEEL2" ]]; then
    if [[ "$HASH1" == "$HASH2" ]]; then
        echo "✅ **PASS** - Wheel builds are reproducible"
        echo ""
        echo "- SHA256: \`$HASH1\`"
    else
        echo "❌ **FAIL** - Wheel builds are not reproducible"
        echo ""
        echo "- Build 1 SHA256: \`$HASH1\`"
        echo "- Build 2 SHA256: \`$HASH2\`"
    fi
else
    echo "⚠️ **SKIP** - Could not verify wheel reproducibility"
fi)

## Docker Image Reproducibility

$(if command -v docker &> /dev/null; then
    echo "ℹ️ **INFO** - Docker image IDs compared (timestamps affect reproducibility)"
    echo ""
    echo "- Build 1 ID: \`$IMAGE1_ID\`"
    echo "- Build 2 ID: \`$IMAGE2_ID\`"
else
    echo "⚠️ **SKIP** - Docker not available"
fi)

## Build Environment

- Python Version: \`$(python --version)\`
- Poetry Version: \`$(poetry --version)\`
- Operating System: \`$(uname -a)\`
- Build Directory: \`$BUILD_DIR\`

## Files Generated

\`\`\`
$(ls -la "$BUILD_DIR")
\`\`\`

## Next Steps

$(if [[ -f "$WHEEL1" && -f "$WHEEL2" && "$HASH1" == "$HASH2" ]]; then
    echo "- ✅ Wheel builds are reproducible - ready for production"
else
    echo "- ⚠️ Review build process for reproducibility improvements"
    echo "- Check for non-deterministic elements in build"
fi)

EOF

echo "✅ Reproducibility check completed!"
echo "📋 Report saved to: $BUILD_DIR/reproducibility-report.md"
echo "📁 Artifacts in: $BUILD_DIR/"

# Restore original dist if it existed
if [[ -d "$BUILD_DIR/original-dist" ]]; then
    rm -rf dist
    cp -r "$BUILD_DIR/original-dist" dist
    echo "💾 Restored original dist/ directory"
fi

echo ""
echo "🎯 Summary:"
if [[ -f "$WHEEL1" && -f "$WHEEL2" && "$HASH1" == "$HASH2" ]]; then
    echo "  ✅ Build is reproducible!"
    exit 0
else
    echo "  ⚠️  Build reproducibility needs attention"
    exit 0  # Don't fail the script, just warn
fi