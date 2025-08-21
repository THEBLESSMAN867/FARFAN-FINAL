#!/bin/bash
set -e

echo "Starting PDT ingestion engine with optimized configuration..."

# Prewarm Python imports
echo "Prewarming Python imports..."
python -c "import main" || {
    echo "Warning: Failed to prewarm imports, continuing with startup..."
}

# Start uvicorn with optimized flags for debugging
echo "Starting uvicorn server..."
exec uvicorn main:app \
    --host 0.0.0.0 \
    --port 8080 \
    --no-reload \
    --workers 1 \
    --log-level critical