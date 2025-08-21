#!/bin/bash
set -euo pipefail

# scan_image.sh - Docker image vulnerability scanning

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Configuration
IMAGE_NAME="${1:-pdt-ingest:latest}"
OUTPUT_DIR="${ROOT_DIR}/security-reports"
PROJECT_NAME="pdt-ingest"
VERSION=$(poetry version --short 2>/dev/null || echo "unknown")
SEVERITY="${TRIVY_SEVERITY:-CRITICAL,HIGH,MEDIUM}"
EXIT_CODE="${TRIVY_EXIT_CODE:-1}"

echo "🔍 Scanning Docker image for vulnerabilities..."
echo "  🐳 Image: $IMAGE_NAME"
echo "  📁 Reports: $OUTPUT_DIR"
echo "  🚨 Severity: $SEVERITY"

cd "$ROOT_DIR"

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Check if trivy is available
if ! command -v trivy &> /dev/null; then
    echo "❌ trivy is required but not installed."
    echo "📥 Install trivy:"
    echo "   # macOS: brew install aquasecurity/trivy/trivy"
    echo "   # Linux: wget -qO- https://aquasecurity.github.io/trivy-repo/deb/public.key | sudo apt-key add -"
    echo "   #        apt-get update && apt-get install trivy"
    exit 1
fi

echo "🔄 Updating vulnerability database..."
trivy image --download-db-only

# Generate detailed JSON report
echo "📄 Generating detailed vulnerability report..."
trivy image \
    --format json \
    --output "$OUTPUT_DIR/trivy-${VERSION}-$(date +%Y%m%d-%H%M%S).json" \
    --severity "$SEVERITY" \
    "$IMAGE_NAME"

# Generate human-readable report
echo "📋 Generating human-readable report..."
trivy image \
    --format table \
    --output "$OUTPUT_DIR/trivy-${VERSION}-$(date +%Y%m%d-%H%M%S).txt" \
    --severity "$SEVERITY" \
    "$IMAGE_NAME"

# Generate SARIF report for GitHub Security tab
echo "🔒 Generating SARIF report..."
trivy image \
    --format sarif \
    --output "$OUTPUT_DIR/trivy-${VERSION}-$(date +%Y%m%d-%H%M%S).sarif" \
    --severity "$SEVERITY" \
    "$IMAGE_NAME"

# Scan for secrets
echo "🔐 Scanning for secrets and sensitive files..."
trivy image \
    --scanners secret \
    --format json \
    --output "$OUTPUT_DIR/trivy-secrets-${VERSION}-$(date +%Y%m%d-%H%M%S).json" \
    "$IMAGE_NAME"

# Configuration scan
echo "⚙️  Scanning configuration files..."
trivy image \
    --scanners config \
    --format json \
    --output "$OUTPUT_DIR/trivy-config-${VERSION}-$(date +%Y%m%d-%H%M%S).json" \
    "$IMAGE_NAME"

echo "📊 Scan Summary:"
echo "  📁 Reports location: $OUTPUT_DIR"
echo "  📄 Files generated:"
ls -la "$OUTPUT_DIR"

# Final scan with exit code (this will fail the build if vulnerabilities found)
echo "🚨 Final vulnerability check (may fail build)..."
echo "  This scan will exit with code $EXIT_CODE if $SEVERITY vulnerabilities are found"

trivy image \
    --exit-code "$EXIT_CODE" \
    --severity "$SEVERITY" \
    --format table \
    "$IMAGE_NAME"

if [[ $? -eq 0 ]]; then
    echo "✅ No blocking vulnerabilities found!"
else
    echo "❌ Blocking vulnerabilities detected!"
    echo "📋 Check the detailed reports in: $OUTPUT_DIR"
    exit $EXIT_CODE
fi